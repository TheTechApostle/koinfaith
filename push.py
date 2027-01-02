"""Web Push: phone and desktop notifications while KOIN is closed."""
import os, json, threading
from flask import request, jsonify
import pgdb as sqlite3

SCHEMA = """
create table if not exists push_subs(endpoint text primary key, user_id int, data text);
create table if not exists push_cursor(kind text primary key, last int);
"""
KINDS = {'notifs': 'select id, user_id as uid, text as body, link from notifs where id>? order by id limit 5000',
         'messages': "select m.id, m.recipient as uid, u.name as body, m.sender from messages m join users u on u.id=m.sender where m.id>? and coalesce(m.kind,'')<>'call' order by m.id limit 5000"}

def register(app, db, me, err, dbpath):
    key, private = os.environ.get('VAPID_PUBLIC_KEY', ''), os.environ.get('VAPID_PRIVATE_KEY', '')
    lock = threading.Lock()
    # the push services need a contact address; accept "you@site.com", quotes or a blank value
    subject = os.environ.get('VAPID_SUBJECT', '').strip().strip('"\'').strip()
    if not subject.startswith(('mailto:', 'https://')):
        subject = 'mailto:' + (subject if '@' in subject else 'admin@example.com')

    def deliver():
        if not lock.acquire(blocking=False): return
        try:
            from pywebpush import webpush, WebPushException
            con = sqlite3.connect(dbpath); con.row_factory = sqlite3.Row
            for kind, sql in KINDS.items():
                cur = con.execute('select last from push_cursor where kind=?', (kind,)).fetchone()
                if not cur: continue
                for r in con.execute(sql, (cur['last'],)).fetchall():
                    # claim the row first so two workers never send it twice
                    if not con.execute('update push_cursor set last=? where kind=? and last<?', (r['id'], kind, r['id'])).rowcount: continue
                    con.commit()
                    msg = dict(title='KOIN', body=r['body'], url='/' + (r['link'] or '')) if kind == 'notifs' else dict(title='KOIN', body=f"New message from {r['body']}", url=f"/#/messages/{r['sender']}")
                    for s in con.execute('select endpoint,data from push_subs where user_id=?', (r['uid'],)).fetchall():
                        try: webpush(json.loads(s['data']), json.dumps(msg), vapid_private_key=private, vapid_claims={'sub': subject}, timeout=8)
                        except WebPushException as e:
                            if getattr(e.response, 'status_code', 0) in (404, 410): con.execute('delete from push_subs where endpoint=?', (s['endpoint'],))
            con.commit(); con.close()
        except Exception: app.logger.exception('push failed')
        finally: lock.release()

    @app.after_request
    def push_new(resp):
        if key and private and request.method != 'GET' and resp.status_code < 300: threading.Thread(target=deliver, daemon=True).start()
        return resp

    @app.get('/api/push/key')
    def push_key(): return jsonify(key=key)

    @app.post('/api/push/subscribe')
    def push_subscribe():
        d = request.get_json(silent=True) or {}
        url = str(d.get('endpoint') or '')
        if not me(): return err('Log in first', 401)
        if not url.startswith('https://') or not d.get('keys'): return err('Invalid subscription')
        for kind in KINDS:  # start from now, never replay old notifications
            if not db().execute('select 1 from push_cursor where kind=?', (kind,)).fetchone():
                db().execute(f'insert into push_cursor(kind,last) select ?, coalesce(max(id),0) from {kind}', (kind,))
        db().execute('delete from push_subs where endpoint=?', (url,))
        db().execute('insert into push_subs(endpoint,user_id,data) values(?,?,?)', (url, me(), json.dumps(d)))
        db().commit()
        return jsonify(ok=True)

    @app.post('/api/push/unsubscribe')
    def push_unsubscribe():
        db().execute('delete from push_subs where endpoint=? and user_id=?', (str((request.get_json(silent=True) or {}).get('endpoint') or ''), me() or 0)); db().commit()
        return jsonify(ok=True)
