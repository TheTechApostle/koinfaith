"""@handle suggestions and the Bible Trivia page."""
from flask import request, jsonify, render_template, redirect
import safety

def register(app, db, me):
    @app.get('/api/handles')
    def handle_suggestions():
        q = request.args.get('q', '').strip().lstrip('@').lower()
        if not me() or not q: return jsonify([])
        hidden = safety.hidden(db(), me(), mutes=False)
        like = q.replace('%', '').replace('_', '\\_') + '%'
        rows = db().execute("select id,name,handle from users where id!=? and (lower(handle) like ? or lower(name) like ?) order by name limit 20", (me(), like, like)).fetchall()
        return jsonify([dict(name=r['name'], handle=r['handle']) for r in rows if r['id'] not in hidden][:8])

    @app.get('/games')
    def bible_games():
        return render_template('games.html') if me() else redirect('/')

    @app.get('/games/bible-trivia')
    def bible_trivia():
        return render_template('trivia.html') if me() else redirect('/')
