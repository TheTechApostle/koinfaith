"""Forgot-password: emailed, single-use link that expires in 30 minutes."""
import os, secrets, hashlib, datetime, threading
from flask import request, jsonify, render_template
from werkzeug.security import generate_password_hash
import mailer

SCHEMA = "create table if not exists pw_resets(token text primary key, user_id int, expires text, used int default 0);"

def register(app, db, me, err, now):
    h = lambda t: hashlib.sha256(t.encode()).hexdigest()
    utc = lambda m=0: (datetime.datetime.utcnow() + datetime.timedelta(minutes=m)).strftime('%Y-%m-%d %H:%M:%S')

    @app.get('/forgot')
    def forgot_page(): return render_template('reset.html', mode='forgot')

    @app.post('/api/forgot')
    def forgot():
        email = str((request.get_json(silent=True) or {}).get('email') or '').strip().lower()
        u = db().execute('select id from users where lower(email)=?', (email,)).fetchone()
        base = (os.environ.get('KOIN_APP_URL') or '').rstrip('/') or (request.url_root.rstrip('/') if request.host.split(':')[0] in ('localhost', '127.0.0.1') else '')
        if u and base and not db().execute('select 1 from pw_resets where user_id=? and expires>?', (u['id'], utc(28))).fetchone():
            token = secrets.token_urlsafe(32)
            db().execute('insert into pw_resets(token,user_id,expires) values(?,?,?)', (h(token), u['id'], utc(30))); db().commit()
            threading.Thread(target=mailer.send_koin_email, daemon=True, args=(email, 'Reset your KOIN password', 'Reset your password',
                'Use this link within 30 minutes. If you did not ask for it, ignore this email.', '', 'Choose a new password', f'{base}/reset/{token}')).start()
        # same answer either way, so nobody can find out who has an account
        return jsonify(ok=True, message='If that email has a KOIN account, a reset link is on its way. Check your spam folder too.')

    @app.get('/reset/<token>')
    def reset_page(token): return render_template('reset.html', mode='reset'), 200, {'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store'}

    @app.post('/reset/<token>')
    def reset(token):
        pw = str((request.get_json(silent=True) or {}).get('password') or '').strip()
        if len(pw) < 8: return err('Use at least 8 characters')
        r = db().execute('select user_id from pw_resets where token=? and used=0 and expires>?', (h(token), utc())).fetchone()
        if not r: return err('This link has expired or was already used', 410)
        db().execute('update users set pw=? where id=?', (generate_password_hash(pw), r['user_id']))
        db().execute('update pw_resets set used=1 where user_id=?', (r['user_id'],)); db().commit()
        return jsonify(ok=True, message='Password changed. You can now log in.')
