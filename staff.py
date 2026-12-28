"""Extra powers for the admin and moderators: warnings, post removal, group adding, automatic friendship."""
from flask import request, jsonify
from safety import delete_content

SCHEMA = "create table if not exists staff_links(staff int, other int, primary key(staff, other));"
STAFF = ('mod', 'admin')

def register(app, db, me, err, now, uploads):
    def role(uid):
        r = db().execute('select role from users where id=?', (uid or 0,)).fetchone()
        return (r['role'] or 'user') if r else None

    def allowed(target):
        """Staff act on members; only the admin acts on moderators; nobody acts on an admin."""
        mine, theirs = role(me()), role(target)
        return mine in STAFF and theirs is not None and (theirs == 'user' or (theirs == 'mod' and mine == 'admin'))

    def notify(uid, text):
        db().execute('insert into notifs(user_id,text,link,created) values(?,?,?,?)', (uid, text, '#/feed', now()))

    def log(action, kind, ref, target, note):
        db().execute('insert into mod_log(mod_id,action,kind,ref_id,target,note,created) values(?,?,?,?,?,?,?)', (me(), action, kind, ref, target, note, now()))

    def sync_friends():
        con = db()
        # someone who is no longer staff loses only the friendships created automatically
        for r in con.execute("select l.staff, l.other from staff_links l join users u on u.id=l.staff where coalesce(u.role,'user') not in ('mod','admin')").fetchall():
            a, b = r['staff'], r['other']
            con.execute('delete from friends where (requester=? and addressee=?) or (requester=? and addressee=?)', (a, b, b, a))
            con.execute('delete from staff_links where staff=? and other=?', (a, b))
        people = [r['id'] for r in con.execute('select id from users').fetchall()]
        blocked = {frozenset((r['blocker'], r['blocked'])) for r in con.execute('select blocker,blocked from blocks').fetchall()}
        for s in con.execute("select id from users where role in ('mod','admin')").fetchall():
            sid = s['id']
            have = {}
            for r in con.execute('select requester,addressee,status from friends where requester=? or addressee=?', (sid, sid)).fetchall():
                have[r['addressee'] if r['requester'] == sid else r['requester']] = r['status']
            for uid in people:
                if uid == sid or have.get(uid) == 'accepted' or frozenset((sid, uid)) in blocked: continue
                if uid in have:
                    con.execute("update friends set status='accepted' where (requester=? and addressee=?) or (requester=? and addressee=?)", (sid, uid, uid, sid))
                else:
                    con.execute("insert into friends(requester,addressee,status,created) values(?,?,'accepted',?)", (sid, uid, now()))
                    con.execute('insert or ignore into staff_links values(?,?)', (sid, uid))
        con.commit()

    @app.after_request
    def keep_staff_friends(resp):
        if resp.status_code < 300 and (request.endpoint in ('register', 's_role') or (request.endpoint == 'whoami' and role(me()) in STAFF)):
            try: sync_friends()
            except Exception: app.logger.exception('staff friend sync failed')
        return resp

    @app.post('/api/mod/users/<int:uid>/warn')
    def staff_warn(uid):
        if not allowed(uid): return err('You can’t warn this account', 403)
        note = str((request.get_json(silent=True) or {}).get('note') or '').strip()[:300]
        if not note: return err('Write the warning message')
        notify(uid, 'Warning from KOIN moderation about the community guidelines: ' + note)
        log('warn', 'user', uid, uid, note); db().commit()
        return jsonify(ok=True)

    @app.post('/api/mod/posts/<int:pid>/remove')
    def staff_remove_post(pid):
        if role(me()) not in STAFF: return err('Moderators only', 403)
        p = db().execute('select user_id from posts where id=?', (pid,)).fetchone()
        if not p: return err('Post not found', 404)
        if not allowed(p['user_id']): return err('You can’t remove this person’s post', 403)
        note = str((request.get_json(silent=True) or {}).get('note') or '').strip()[:300]
        delete_content(db(), 'post', pid, uploads)
        notify(p['user_id'], 'A moderator removed your post because it broke the community guidelines.' + (f' Note: {note}' if note else ''))
        log('remove', 'post', pid, p['user_id'], note); db().commit()
        return jsonify(ok=True)

    @app.get('/api/mod/groups')
    def staff_groups():
        if role(me()) not in STAFF: return err('Moderators only', 403)
        return jsonify([dict(r) for r in db().execute('select id,name from communities order by name').fetchall()])

    @app.post('/api/mod/groups/<int:gid>/members')
    def staff_add_member(gid):
        if role(me()) not in STAFF: return err('Moderators only', 403)
        try: uid = int((request.get_json(silent=True) or {}).get('user_id'))
        except (TypeError, ValueError): return err('Choose a member')
        g = db().execute('select name from communities where id=?', (gid,)).fetchone()
        if not g or role(uid) is None: return err('Group or member not found', 404)
        if db().execute('select 1 from cmembers where community_id=? and user_id=?', (gid, uid)).fetchone(): return err('Already in that group')
        db().execute("insert into cmembers(community_id,user_id,role,created) values(?,?,'member',?)", (gid, uid, now()))
        notify(uid, f'A moderator added you to the group {g["name"]}.')
        log('add to group', 'group', gid, uid, ''); db().commit()
        return jsonify(ok=True)
