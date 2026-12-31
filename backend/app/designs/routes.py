"""Saved heatmap designs API."""
from flask import Blueprint, request, jsonify, current_app
from itsdangerous import BadSignature, URLSafeSerializer
from app.extensions import db
from app.models.design import HeatmapDesign, PublicShare
from app.config import get_settings

bp = Blueprint("designs", __name__)


def _token_serializer() -> URLSafeSerializer:
    secret = current_app.config.get("SECRET_KEY") or get_settings().secret_key
    return URLSafeSerializer(secret, salt="gitch-design-owner")


def _sign_owner_token(public_id: str) -> str:
    return _token_serializer().dumps({"public_id": public_id})


def _verify_owner_token(public_id: str) -> bool:
    token = (
        request.headers.get("X-Design-Token")
        or request.args.get("token")
        or (request.get_json(silent=True) or {}).get("edit_token")
    )
    if not token:
        return False
    try:
        payload = _token_serializer().loads(token)
        return payload.get("public_id") == public_id
    except BadSignature:
        return False


@bp.get("")
def list_designs():
    """List designs (optionally filter by username)."""
    username = request.args.get("username")
    q = HeatmapDesign.query
    if username:
        q = q.filter_by(github_username=username.lower())
    designs = q.order_by(HeatmapDesign.updated_at.desc()).limit(50).all()
    return jsonify({
        "ok": True,
        "designs": [_serialize(d) for d in designs],
    })


@bp.post("")
def create_design():
    body = request.get_json(silent=True) or {}
    username = (body.get("github_username") or body.get("username") or "").strip().lower()
    if not username:
        return jsonify({"ok": False, "error": "github_username is required"}), 400

    design = HeatmapDesign(
        github_username=username,
        name=body.get("name") or "Untitled Design",
        description=body.get("description"),
        theme_id=body.get("theme_id") or "classic",
        visualization_type=body.get("visualization_type") or "calendar",
        config=body.get("config") or {},
        is_public=bool(body.get("is_public", False)),
    )
    db.session.add(design)
    db.session.commit()

    # Auto-create public share if public
    if design.is_public:
        share = PublicShare(
            design_id=design.id,
            username=username,
            render_config=design.config,
        )
        db.session.add(share)
        db.session.commit()

    return jsonify({
        "ok": True,
        "design": _serialize(design),
        "edit_token": _sign_owner_token(design.public_id),
    }), 201


@bp.get("/<public_id>")
def get_design(public_id: str):
    design = HeatmapDesign.query.filter_by(public_id=public_id).first()
    if not design:
        return jsonify({"ok": False, "error": "Design not found"}), 404
    return jsonify({"ok": True, "design": _serialize(design)})


@bp.patch("/<public_id>")
def update_design(public_id: str):
    design = HeatmapDesign.query.filter_by(public_id=public_id).first()
    if not design:
        return jsonify({"ok": False, "error": "Design not found"}), 404
    if not _verify_owner_token(public_id):
        return jsonify({"ok": False, "error": "Forbidden: missing or invalid X-Design-Token"}), 403
    body = request.get_json(silent=True) or {}
    for field in ("name", "description", "theme_id", "visualization_type", "config", "is_public"):
        if field in body:
            setattr(design, field, body[field])
    db.session.commit()
    return jsonify({"ok": True, "design": _serialize(design)})


@bp.delete("/<public_id>")
def delete_design(public_id: str):
    design = HeatmapDesign.query.filter_by(public_id=public_id).first()
    if not design:
        return jsonify({"ok": False, "error": "Design not found"}), 404
    if not _verify_owner_token(public_id):
        return jsonify({"ok": False, "error": "Forbidden: missing or invalid X-Design-Token"}), 403
    db.session.delete(design)
    db.session.commit()
    return jsonify({"ok": True})


@bp.post("/<public_id>/duplicate")
def duplicate_design(public_id: str):
    design = HeatmapDesign.query.filter_by(public_id=public_id).first()
    if not design:
        return jsonify({"ok": False, "error": "Design not found"}), 404
    clone = HeatmapDesign(
        github_username=design.github_username,
        name=f"{design.name} (copy)",
        description=design.description,
        theme_id=design.theme_id,
        visualization_type=design.visualization_type,
        config=dict(design.config or {}),
        is_public=False,
    )
    db.session.add(clone)
    db.session.commit()
    return jsonify({
        "ok": True,
        "design": _serialize(clone),
        "edit_token": _sign_owner_token(clone.public_id),
    }), 201


def _serialize(d: HeatmapDesign) -> dict:
    settings = get_settings()
    return {
        "id": d.id,
        "public_id": d.public_id,
        "github_username": d.github_username,
        "name": d.name,
        "description": d.description,
        "theme_id": d.theme_id,
        "visualization_type": d.visualization_type,
        "config": d.config,
        "is_public": d.is_public,
        "view_count": d.view_count,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "updated_at": d.updated_at.isoformat() if d.updated_at else None,
        "embed_url": f"{settings.public_svg_base_url}/{d.github_username}.svg?theme={d.theme_id}",
    }
