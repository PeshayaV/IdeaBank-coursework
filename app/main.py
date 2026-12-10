from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import check_db_connection, get_session
from app.models import (
    AppUser,
    Discussion,
    Initiative,
    InitiativeChange,
    Message,
    Proposal,
    Role,
)
from app.routers.auth import router as auth_router
from app.schemas import (
    InitiativeChangeRead,
    InitiativeCreate,
    InitiativeRead,
    InitiativeTypeUpdate,
    MessageCreate,
    MessageRead,
    RoleRead,
    StatusUpdate,
)
from app.security import get_current_user, require_moderator


app = FastAPI(title="IdeaBank API")
app.include_router(auth_router)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def ui_home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def database_health_check() -> dict[str, str]:
    check_db_connection()
    return {"status": "ok", "database": "connected"}


@app.get("/roles", response_model=list[RoleRead])
def list_roles(session: Session = Depends(get_session)) -> list[Role]:
    statement = select(Role).order_by(Role.role_id)
    return list(session.scalars(statement).all())


@app.get("/initiatives", response_model=list[InitiativeRead])
def list_initiatives(
    _current_user: AppUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Initiative]:
    statement = select(Initiative).order_by(Initiative.initiative_id)
    return list(session.scalars(statement).all())


@app.post("/initiatives", response_model=InitiativeRead, status_code=201)
def create_initiative(
    data: InitiativeCreate,
    current_user: AppUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Initiative:
    initiative = Initiative(
        title=data.title,
        description=data.description,
        expected_result=data.expected_result,
        initiative_type=data.initiative_type,
        author_id=current_user.user_id,
    )

    try:
        session.add(initiative)
        session.flush()

        if data.initiative_type == "DISCUSSION":
            session.add(Discussion(initiative_id=initiative.initiative_id))
        else:
            session.add(Proposal(initiative_id=initiative.initiative_id))

        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Не удалось создать инициативу. Проверь данные.",
        ) from error

    session.refresh(initiative)
    return initiative


@app.patch(
    "/initiatives/{initiative_id}/type",
    response_model=InitiativeRead,
)
def change_initiative_type(
    initiative_id: int,
    data: InitiativeTypeUpdate,
    current_user: AppUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Initiative:
    initiative = session.get(Initiative, initiative_id)
    if initiative is None:
        raise HTTPException(status_code=404, detail="Инициатива не найдена.")

    old_type = initiative.initiative_type
    new_type = data.initiative_type

    if old_type == new_type:
        raise HTTPException(
            status_code=409,
            detail="Инициатива уже имеет этот тип.",
        )

    if old_type == "DISCUSSION":
        old_subtype = session.get(Discussion, initiative_id)
    else:
        old_subtype = session.get(Proposal, initiative_id)

    if old_subtype is None:
        raise HTTPException(
            status_code=409,
            detail="Не найдена запись текущего подтипа инициативы.",
        )

    if new_type == "PROPOSAL":
        result = data.expected_result or initiative.expected_result
        if result is None or not result.strip():
            raise HTTPException(
                status_code=422,
                detail="Для предложения укажи ожидаемый результат.",
            )
        initiative.expected_result = result.strip()

    try:
        session.delete(old_subtype)
        initiative.initiative_type = new_type

        if new_type == "DISCUSSION":
            session.add(Discussion(initiative_id=initiative_id))
        else:
            session.add(Proposal(initiative_id=initiative_id))

        session.add(
            InitiativeChange(
                initiative_id=initiative_id,
                changed_by_user_id=current_user.user_id,
                change_kind="TYPE",
                old_value=old_type,
                new_value=new_type,
            )
        )

        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Не удалось изменить тип инициативы.",
        ) from error

    session.refresh(initiative)
    return initiative


@app.get(
    "/initiatives/{initiative_id}/history",
    response_model=list[InitiativeChangeRead],
)
def list_initiative_history(
    initiative_id: int,
    _current_user: AppUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[InitiativeChange]:
    initiative = session.get(Initiative, initiative_id)
    if initiative is None:
        raise HTTPException(status_code=404, detail="Инициатива не найдена.")

    statement = (
        select(InitiativeChange)
        .where(InitiativeChange.initiative_id == initiative_id)
        .order_by(InitiativeChange.changed_at, InitiativeChange.change_id)
    )
    return list(session.scalars(statement).all())


@app.patch(
    "/initiatives/{initiative_id}/status",
    response_model=InitiativeRead,
)
def change_initiative_status(
    initiative_id: int,
    data: StatusUpdate,
    moderator: AppUser = Depends(require_moderator),
    session: Session = Depends(get_session),
) -> Initiative:
    initiative = session.get(Initiative, initiative_id)
    if initiative is None:
        raise HTTPException(status_code=404, detail="Инициатива не найдена.")

    old_status = initiative.current_status
    if old_status == data.status:
        raise HTTPException(
            status_code=409,
            detail="Инициатива уже имеет этот статус.",
        )

    initiative.current_status = data.status
    session.add(
        InitiativeChange(
            initiative_id=initiative_id,
            changed_by_user_id=moderator.user_id,
            change_kind="STATUS",
            old_value=old_status,
            new_value=data.status,
        )
    )

    session.commit()
    session.refresh(initiative)
    return initiative


@app.get(
    "/initiatives/{initiative_id}/messages",
    response_model=list[MessageRead],
)
def list_initiative_messages(
    initiative_id: int,
    _current_user: AppUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Message]:
    if session.get(Initiative, initiative_id) is None:
        raise HTTPException(status_code=404, detail="Инициатива не найдена.")

    statement = (
        select(Message)
        .where(Message.initiative_id == initiative_id)
        .order_by(Message.sent_at, Message.message_id)
    )
    return list(session.scalars(statement).all())


@app.post(
    "/initiatives/{initiative_id}/messages",
    response_model=MessageRead,
    status_code=201,
)
def create_initiative_message(
    initiative_id: int,
    data: MessageCreate,
    current_user: AppUser = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Message:
    if session.get(Initiative, initiative_id) is None:
        raise HTTPException(status_code=404, detail="Инициатива не найдена.")

    message = Message(
        text=data.text,
        initiative_id=initiative_id,
        sender_id=current_user.user_id,
    )
    session.add(message)

    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Не удалось сохранить сообщение.",
        ) from error

    session.refresh(message)
    return message
