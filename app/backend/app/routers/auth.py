from fastapi import APIRouter

router = APIRouter(prefix="/auth", tags=["auth"])

# Auth is handled by frontend (Supabase) and AuthMiddleware validates JWT on each request.
# Optional: add /auth/me that returns current user from request.state.user_id if needed.


@router.get("/me")
async def me():
    """Placeholder: actual implementation requires Request and returns user info from request.state.user_id."""
    return {"message": "Use protected routes with Authorization header"}
