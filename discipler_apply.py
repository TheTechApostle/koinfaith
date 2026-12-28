"""Invitation-only discipler registration (standalone page) and admin review."""
import os, json, secrets, datetime
from html import escape
from flask import request, jsonify, render_template, redirect
import mailer

SCHEMA = """
create table if not exists discipler_invites(token text primary key, email text default '', created_by int, created text, expires text, used_at text);
create table if not exists discipler_applications(id integer primary key, token text unique, full_name text, email text, phone text, data text, status text default 'pending', note text default '', created text, reviewed_by int, reviewed_at text);
"""
AREAS = ['Christian Walk','Marriage','Relationships & Courtship','Family Life','Prayer','Bible Study & Scripture','Spiritual Growth','New Believers']
DOCTRINES = ['The Trinity','Righteousness','Salvation','Repentance','Restitution','Justification','Christian Marriage','Judgement','The Second Coming of Jesus Christ']
RULES = [
 "This is NOT an offer of employment. No salary, allowance or payment is attached. It is service to God and to His people.",
 "You must be at least 18 years old, and every answer you give must be true.",
 "Teach only what agrees with the Holy Scriptures. Point people to Christ, not to yourself.",
 "Never ask for or accept money, gifts, loans or favours from anyone you disciple.",
 "No romantic or sexual advances, harassment or manipulation of any kind.",
 "Keep what people share with you confidential. If someone's life or a child's safety is at risk, report it at once to KOIN administrators and the proper authorities.",
 "Do not disciple anyone under 18 unless KOIN has approved it and a parent or guardian consents.",
 "You are not a substitute for a doctor, counsellor or lawyer. Refer people to professional help when needed.",
 "Encourage each person to belong to a local church. Do not recruit them away from theirs.",
 "Be patient, respectful and faithful in following up. Tell us if you can no longer serve.",
 "KOIN may decline, suspend or remove any discipler, especially for breaking these rules.",
]
# name, label, required, maximum length, minimum length
FIELDS = [('full_name','Full name',1,120,3),('address','Address',1,300,8),('email','Email address',1,160,6),('phone','Phone number',1,30,7),
 ('social','Social media link',0,250,0),('church','Church you attend',1,160,2),('minister_role','Your ministry role',0,300,0),
 ('salvation','Your salvation experience',1,3000,80),('sanctified_story','Your experience and walk with God',0,3000,0),
 ('doctrine_note','Comments on the doctrines',0,1500,0)]

def register(app, db, me, err, now):
    base = lambda: (os.environ.get('KOIN_APP_URL') or request.url_root).rstrip('/')
    link = lambda t: f"{base()}/disciple/apply/{t}"

    def admin():
        u = db().execute('select role from users where id=?', (me() or 0,)).fetchone()
        return None if u and u['role'] == 'admin' else err('Administrator access required', 403)

    def user_for(email):
        return db().execute('select id from users where lower(email)=?', (email,)).fetchone()

    def notify(uid, text):
        db().execute('insert into notifs(user_id,text,link,created) values(?,?,?,?)', (uid, text, '#/growth/discipleship', now()))

    def mail(to, subject, intro, url=None, label=None):
        return mailer.send_koin_email(to, subject, subject, escape(intro), '', label, url,
                                      'You received this about a KOIN discipler registration.')

    def open_invite(token):
        r = db().execute('select * from discipler_invites where token=?', (token,)).fetchone()
        return r if r and not r['used_at'] and r['expires'] > now() else None

    @app.get('/disciple/apply/<token>')
    def discipler_form(token):
        inv = open_invite(token)
        page = render_template('discipler_apply.html', inv=inv, token=token, areas=AREAS, doctrines=DOCTRINES, rules=RULES)
        return page, 200 if inv else 410, {'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'}

    @app.post('/disciple/apply/<token>')
    def discipler_submit(token):
        inv = open_invite(token)
        if not inv: return err('This invitation link has expired or has already been used.', 410)
        d = request.get_json(silent=True)
        if not isinstance(d, dict): return err('Invalid submission')
        a = {}
        for key, label, required, high, low in FIELDS:
            v = str(d.get(key) or '').strip()
            if required and not v: return err(f'{label} is required')
            if v and len(v) < low: return err(f'{label}: please write at least {low} characters')
            if len(v) > high: return err(f'{label} is too long')
            a[key] = v
        a['email'] = a['email'].lower()
        if '@' not in a['email'] or '.' not in a['email'].split('@')[-1] or ' ' in a['email']: return err('Enter a valid email address')
        if inv['email'] and a['email'] != inv['email']: return err('Use the email address your invitation was sent to')
        if sum(ch.isdigit() for ch in a['phone']) < 7: return err('Enter a valid phone number')
        if a['social'] and not a['social'].lower().startswith(('http://', 'https://')): return err('Social media link must start with https://')
        for key in ('minister', 'sanctified'):
            if d.get(key) not in ('Yes', 'No'): return err('Please answer all Yes/No questions')
            a[key] = d[key]
        if a['minister'] == 'Yes' and not a['minister_role']: return err('Tell us your ministry role')
        if a['sanctified'] == 'Yes' and len(a['sanctified_story']) < 80: return err('Explain your experience and walk with God (80+ characters)')
        beliefs = d.get('beliefs') if isinstance(d.get('beliefs'), dict) else {}
        if any(beliefs.get(x) not in ('Yes', 'No') for x in DOCTRINES): return err('Answer every doctrine question')
        a['beliefs'] = {x: beliefs[x] for x in DOCTRINES}
        a['areas'] = [x for x in (d.get('areas') or []) if x in AREAS]
        if not a['areas']: return err('Choose at least one area of discipleship')
        if d.get('agree') is not True: return err('You must accept the rules and consent to the review')
        con = db()
        if con.execute("select 1 from discipler_applications where email=? and status in ('pending','approved')", (a['email'],)).fetchone():
            return err('An application with this email is already pending or approved', 409)
        if not con.execute('update discipler_invites set used_at=? where token=? and used_at is null', (now(), token)).rowcount:
            return err('This invitation has already been used', 409)
        con.execute('insert into discipler_applications(token,full_name,email,phone,data,created) values(?,?,?,?,?,?)',
                    (token, a['full_name'], a['email'], a['phone'], json.dumps(a), now()))
        msg = 'Thank you. We have received your discipler application. We will review your details and get back to you.'
        u = user_for(a['email'])
        if u: notify(u['id'], msg)
        for r in con.execute("select id from users where role='admin'").fetchall():
            notify(r['id'], f"New discipler application from {a['full_name']}")
        con.commit()
        sent = mail(a['email'], 'We received your discipler application', f"Dear {a['full_name']}, {msg}")
        return jsonify(ok=True, message=msg, emailed=sent), 201

    @app.get('/admin/disciplers')
    def discipler_admin_page():
        return redirect('/') if admin() else render_template('discipler_admin.html')

    @app.route('/admin/disciplers/preview', methods=['GET', 'POST'])
    def discipler_preview():
        if admin(): return redirect('/')
        if request.method == 'POST': return err('This is a preview. Nothing is saved.')
        return render_template('discipler_apply.html', inv={'email': ''}, areas=AREAS, doctrines=DOCTRINES, rules=RULES)

    @app.get('/api/admin/discipler-applications')
    def discipler_list():
        e = admin()
        if e: return e
        rows = db().execute('select * from discipler_applications order by created desc').fetchall()
        return jsonify(applications=[dict(id=r['id'], status=r['status'], created=r['created'], note=r['note'],
            linked=bool(user_for(r['email'])), details=json.loads(r['data'])) for r in rows])

    @app.post('/api/admin/discipler-invites')
    def discipler_invite():
        e = admin()
        if e: return e
        d = request.get_json(silent=True)
        if not isinstance(d, dict): return err('Invalid request')
        email = str(d.get('email') or '').strip().lower()
        token = secrets.token_urlsafe(24)
        expires = (datetime.datetime.utcnow() + datetime.timedelta(days=14)).strftime('%Y-%m-%d %H:%M')
        db().execute('insert into discipler_invites(token,email,created_by,created,expires) values(?,?,?,?,?)', (token, email, me(), now(), expires))
        db().commit()
        sent = bool(email) and mail(email, 'Invitation to register as a KOIN discipler',
            'You are invited to register as a discipler. This personal link works once and expires in 14 days.', link(token), 'Register')
        return jsonify(ok=True, url=link(token), emailed=sent)

    @app.post('/api/admin/discipler-applications/<int:aid>')
    def discipler_review(aid):
        e = admin()
        if e: return e
        d = request.get_json(silent=True) or {}
        action, note = d.get('action'), str(d.get('note') or '').strip()[:500]
        con = db()
        r = con.execute('select * from discipler_applications where id=?', (aid,)).fetchone()
        if not r or action not in ('approve', 'decline', 'link'): return err('Application not found', 404)
        if r['status'] != ('approved' if action == 'link' else 'pending'): return err('This application was already reviewed', 409)
        status = 'declined' if action == 'decline' else 'approved'
        a, u = json.loads(r['data']), user_for(r['email'])
        if action == 'link' and not u: return err('No KOIN account uses that email yet')
        con.execute('update discipler_applications set status=?,note=?,reviewed_by=?,reviewed_at=? where id=?',
                    (status, note or r['note'], me(), now(), aid))
        if status == 'approved':
            text = 'Your discipler application is approved. You will be linked with Christians to be discipled. This is voluntary service with no payment.'
            if u:
                bio = f"{a['church']}. {a['salvation']}"[:1500]
                con.execute("insert into discipler_profiles(user_id,areas,bio,status,reviewed_by,reviewed_at,created) values(?,?,?,'approved',?,?,?) on conflict(user_id) do update set areas=excluded.areas,status='approved',reviewed_by=excluded.reviewed_by,reviewed_at=excluded.reviewed_at",
                            (u['id'], ', '.join(a['areas']), bio, me(), now(), now()))
            else:
                text += f" Create your KOIN account with {r['email']}, then tell the administrator so it can be linked."
        else:
            text = 'Thank you for offering to serve. We are unable to approve your discipler application at this time.'
        if u: notify(u['id'], text)
        con.commit()
        sent = mail(r['email'], 'Your KOIN discipler application', f"Dear {r['full_name']}, {text} {note}".strip(), base(), 'Open KOIN')
        return jsonify(ok=True, status=status, emailed=sent, linked=bool(u))
