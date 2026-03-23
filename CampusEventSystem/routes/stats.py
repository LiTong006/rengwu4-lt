from flask import Blueprint

from api_utils import api_ok
from extensions import db
from models import Activity, Registration

bp = Blueprint("stats", __name__)


# [修改] get_stats 函数
@bp.route("/api/stats")
def get_stats():
    # 1. 基础数据
    total_acts = Activity.query.count()
    total_regs = Registration.query.count()
    pending_audit = Activity.query.filter_by(status=0).count()

    # 2. 图表1：活动分类分布(柱状图)
    cats = (
        db.session.query(Activity.category, db.func.count(Activity.id))
        .group_by(Activity.category)
        .all()
    )

    # 3. 图表2：报名状态占比(饼图)
    checked_in = Registration.query.filter_by(has_checked_in=True).count()
    not_checked = total_regs - checked_in

    # 4. 图表3：近7天活动发布趋势(折线图)
    recent_acts = Activity.query.order_by(Activity.created_at.desc()).limit(7).all()
    trend_data = [{"date": a.created_at.strftime("%m-%d"), "title": a.title} for a in recent_acts][::-1]

    return api_ok(
        {
            "kpi": {
                "total_acts": total_acts,
                "total_regs": total_regs,
                "pending_audit": pending_audit,
                "checked_rate": round(checked_in / total_regs * 100, 1)
                if total_regs > 0
                else 0,
            },
            "chart_category": [{"name": c[0], "value": c[1]} for c in cats],
            "chart_checkin": [
                {"name": "已签到", "value": checked_in},
                {"name": "未签到", "value": not_checked},
            ],
            "chart_trend": trend_data,  # 仅作示例
        }
    )
