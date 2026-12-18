# Auth patterns and route matrix

Snippets for the common stacks; adapt names, keep the properties.

## Password hashing (Python, argon2-cffi)

```python
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)  # 19 MiB

hashed = ph.hash(password)            # stores $argon2id$v=19$m=19456,t=2,p=1$...
try:
    ph.verify(stored_hash, candidate)
except VerifyMismatchError:
    return generic_login_error()
if ph.check_needs_rehash(stored_hash):
    stored_hash = ph.hash(candidate)  # upgrade parameters on login
```

## Session cookie

```
Set-Cookie: __Host-session=<opaque-id>; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=28800
```

Flask: `response.set_cookie("__Host-session", sid, secure=True, httponly=True, samesite="Lax", path="/")`.
Express: `res.cookie("__Host-session", sid, { secure: true, httpOnly: true, sameSite: "lax", path: "/", maxAge: 28800_000 })`.

## JWT verification (Python, PyJWT)

```python
import jwt
from jwt import InvalidTokenError

claims = jwt.decode(
    token,
    key=public_key_for(header_kid),
    algorithms=["RS256"],
    audience="https://api.example.com",
    issuer="https://auth.example.com",
    options={"require": ["exp", "iat", "iss", "aud", "sub"]},
)
```

Never pass `algorithms=["none"]`; never build the key URL from the token header.

## Route guard (FastAPI)

```python
from fastapi import Depends, HTTPException

async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    ...  # verify token, load user, else 401

async def require_owner(order_id: str, user: User = Depends(get_current_user)) -> Order:
    order = await repo.get_for_tenant(order_id, user.tenant_id)  # scoped query
    if order is None:
        raise HTTPException(status_code=404)  # do not reveal other tenants
    return order

@app.get("/orders/{order_id}")
async def read_order(order: Order = Depends(require_owner)) -> OrderOut:
    return OrderOut.from_domain(order)
```

## Route guard (Express)

```js
function requireAuth(req, res, next) {
  if (!req.session?.userId) return res.status(401).json({ error: "unauthenticated" });
  next();
}

router.get("/orders/:id", requireAuth, async (req, res) => {
  const order = await orders.findForTenant(req.params.id, req.session.tenantId);
  if (!order) return res.status(404).json({ error: "not_found" });
  res.json(order);
});
```

## Route authorization matrix

| Route | Anonymous | User A | User B | Admin |
| --- | --- | --- | --- | --- |
| GET /orders | | | | |
| GET /orders/:id | | | | |
| PATCH /orders/:id | | | | |
| DELETE /users/:id | | | | |

Fill every cell with the expected status (401/403/404/200/204) and encode it as a test.

## Shipping checklist

- [ ] Argon2id parameters >= 19 MiB, t=2, p=1 (or bcrypt 10+, PBKDF2 600k for FIPS).
- [ ] Breach-list check on signup and password change; no composition rules, no rotation.
- [ ] Session id >= 64 bits from CSPRNG; regenerated at login and privilege change; invalidated on logout.
- [ ] Cookies Secure, HttpOnly, SameSite, `__Host-` prefix; no tokens in localStorage.
- [ ] Access tokens 5-15 min; refresh rotation with reuse detection; strict algorithm allowlist.
- [ ] MFA available; passkeys or TOTP; recovery codes hashed and single use.
- [ ] Every route has a matrix row and passes it.
- [ ] Object queries scoped by tenant/owner; mass assignment blocked.
- [ ] Login/reset errors generic and rate limited.
- [ ] auth_scan.py exits 0.
