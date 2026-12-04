"""Request guards for authenticated users and administrators."""

from functools import wraps

from flask import g, jsonify

from . import sessions


def require_user(view):
    @wraps(view)
    def guarded(*args, **kwargs):
        g.session = sessions.current_session()
        g.user = sessions.session_user(g.session)
        if g.user is None:
            return jsonify(error="Authentication required"), 401
        return view(*args, **kwargs)

    return guarded


def require_admin(view):
    @require_user
    @wraps(view)
    def guarded(*args, **kwargs):
        if g.user["role"] != "admin":
            return jsonify(error="Administrator access required"), 403
        return view(*args, **kwargs)

    return guarded
