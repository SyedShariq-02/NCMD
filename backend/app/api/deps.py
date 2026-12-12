"""Shared FastAPI route dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query
from sqlmodel import Session

from app.core.database import get_session
from app.core.security import get_current_user, oauth2_scheme
from app.models.user import User


@dataclass(frozen=True)
class PaginationParams:
    limit: int = 50
    offset: int = 0


def get_pagination(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> PaginationParams:
    return PaginationParams(limit=limit, offset=offset)


SessionDep = Annotated[Session, Depends(get_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AccessTokenDep = Annotated[str, Depends(oauth2_scheme)]
PaginationDep = Annotated[PaginationParams, Depends(get_pagination)]
