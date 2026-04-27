from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Alert
from app.schemas.alerts import AlertDismissOut, AlertOut

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut])
async def list_alerts(
    dismissed: bool = False,
    session: AsyncSession = Depends(get_session),
) -> list[AlertOut]:
    stmt = select(Alert)
    if not dismissed:
        stmt = stmt.where(Alert.dismissed_at.is_(None))
    stmt = stmt.order_by(Alert.created_at.desc()).limit(100)
    rows = (await session.execute(stmt)).scalars().all()
    return [
        AlertOut(
            id=a.id,
            kind=a.kind,
            title=a.title,
            body=a.body,
            payload=a.payload,
            created_at=a.created_at,
        )
        for a in rows
    ]


@router.patch("/{alert_id}/dismiss", response_model=AlertDismissOut)
async def dismiss_alert(
    alert_id: int,
    session: AsyncSession = Depends(get_session),
) -> AlertDismissOut:
    a = await session.get(Alert, alert_id)
    if not a:
        raise HTTPException(status_code=404, detail="Alert not found")
    a.dismissed_at = datetime.now(timezone.utc)
    await session.commit()
    return AlertDismissOut(id=a.id, dismissed=True)
