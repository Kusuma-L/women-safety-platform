"""Shared trip state for the SQLite-backed SafeHer pilot. Timestamps are UTC epoch seconds."""
import base64
import binascii
import hashlib
import hmac
from io import BytesIO
import math
import secrets
from datetime import datetime, timedelta
from time import time
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Response
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from database.connection import get_db
from models.booking import Booking
from models.provider import Provider
from models.trip import DriverLicence, RiderDeclaration, Trip, TripIncident
from models.user import User
from schemas.routing import Location, RouteRequest
from services.routing_service import calculate_routes
from utils.dependencies import get_admin_user, get_current_user
from utils.security import SECRET_KEY

router = APIRouter(prefix='/trips', tags=['Shared rides'])
IST = ZoneInfo('Asia/Kolkata')
CAPACITY = {'Auto': 3, 'Bike': 1, 'Scooter': 1, 'Mini': 4, 'Sedan': 4, 'SUV': 6, 'MPV': 6}
ACTIVE = ('pending', 'accepted', 'in_progress')
LANDMARKS = {
    'mg road metro station': (12.9756, 77.6068), 'cubbon park': (12.9763, 77.5929),
    'vidhana soudha': (12.9791, 77.5913), 'kanteerava stadium': (12.9702, 77.5933),
    'garuda mall': (12.9705, 77.6099), 'ub city': (12.9716, 77.5951),
    'commercial street': (12.9836, 77.6082), 'visvesvaraya museum': (12.9751, 77.5960),
    'central bengaluru': (12.9716, 77.5946),
    'shantinagara ttmc': (12.954469, 77.592434), 'shivajinagar bus station': (12.983409, 77.603104),
}


class NewRide(BaseModel):
    vehicle_type: Literal['Auto', 'Bike', 'Scooter', 'Mini', 'Sedan', 'SUV', 'MPV']
    pickup: str = Field(min_length=3, max_length=300)
    destination: str = Field(min_length=3, max_length=300)
    ride_date: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    ride_time: str = Field(pattern=r'^\d{2}:\d{2}(:\d{2})?$')
    ride_type: Literal['Economy', 'Comfort', 'Women+']
    seats: int = Field(ge=1, le=6)
    payment_method: str = Field(min_length=2, max_length=50)
    notes: str = Field(default='', max_length=500)
    booked_for: Literal['self', 'other'] = 'self'
    ride_language: str = Field(default='', max_length=30)
    route_type: Literal[
        'shortest',
        'lower_risk',
        'balanced',
        'recent_incident_free'
    ] = 'shortest'


class Decision(BaseModel):
    status: Literal['accepted', 'rejected']


class Pin(BaseModel):
    pin: str = Field(pattern=r'^[0-9]{4}$')


class Fix(Location):
    recorded_at: float = Field(gt=0, allow_inf_nan=False)
    accuracy: float = Field(ge=0, le=100000, allow_inf_nan=False)


class Helpline(BaseModel):
    number: Literal['112', '181', '1091']


class IncidentStatus(BaseModel):
    status: Literal['acknowledged', 'resolved']


def fail(code, message):
    raise HTTPException(code, message)


def lock(db):
    # SQLite: serialize writers before reading transition state, including PIN attempts.
    db.execute(text('BEGIN IMMEDIATE'))


def coordinates(value):
    key = value.strip().lower()
    if key != 'central bengaluru':
        key = key.removesuffix(' bengaluru').strip(', ')
    key = {'mg road': 'mg road metro station', 'cubbon': 'cubbon park', 'vidhan soudha': 'vidhana soudha', 'shantinagar': 'shantinagara ttmc',
           'shanti nagar': 'shantinagara ttmc', 'shivajinagar': 'shivajinagar bus station',
           'shivaji nagar': 'shivajinagar bus station'}.get(key, key)
    try:
        lat, lon = LANDMARKS.get(key) or tuple(map(float, key.split(',')))
        return Location(lat=lat, lon=lon)
    except ValueError:
        fail(422, 'Choose a listed Bengaluru landmark or enter latitude, longitude.')


def route_for(body, preference='balanced'):
    request = RouteRequest(
        origin=coordinates(body.pickup),
        destination=coordinates(body.destination),
        time=datetime.now(IST),
        preference=preference
    )

    result = calculate_routes(request)

    route = next(
        (r for r in result.routes if r.route_type == preference),
        None
    )

    if route is None:
        fail(422, 'Selected route is unavailable. Please choose another route.')

    return route


def matches(db, user, vehicle=None, date=None, clock=None):
    stmt = select(Provider).join(DriverLicence, DriverLicence.id == Provider.id).where(
        Provider.verified.is_(True), Provider.available.is_(True), Provider.user_id != user.id)
    if vehicle:
        stmt = stmt.where(Provider.vehicle_type == vehicle)
    busy = select(Booking.provider_id).where(Booking.status == 'in_progress')
    if date:
        slot = select(Booking.provider_id).where(Booking.ride_date == date,
                 Booking.ride_time == clock, Booking.status.in_(ACTIVE))
        stmt = stmt.where(Provider.id.not_in(slot))
    return db.scalars(stmt.where(Provider.id.not_in(busy)).order_by(Provider.id)).all()


@router.get('/rates')
def rates(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    result = {}
    for p in matches(db, user):
        result.setdefault(p.vehicle_type, p.fare_per_km)
    return result


@router.post('/declaration', status_code=204)
def declare(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    if not db.get(RiderDeclaration, user.id):
        db.add(RiderDeclaration(id=user.id))
    db.commit()
    return Response(status_code=204)


@router.post('/match', status_code=201)
def match(body: NewRide, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        scheduled = datetime.fromisoformat(f'{body.ride_date}T{body.ride_time}').replace(tzinfo=IST)
    except ValueError:
        fail(422, 'Enter a valid ride date and time.')
    if scheduled < datetime.now(IST) - timedelta(minutes=5):
        fail(422, 'Pick the current time or a future time (IST).')
    if body.seats > CAPACITY[body.vehicle_type]:
        fail(422, 'This vehicle does not have enough passenger seats.')
    if not db.get(RiderDeclaration, user.id):
        fail(403, 'Confirm the rider declaration before booking.')
    route = route_for(body, body.route_type)
    # Release read transaction before acquiring the write lock.
    db.rollback()
    lock(db)
    clock = body.ride_time[:5]
    candidates = matches(db, user, body.vehicle_type, body.ride_date, clock)
    if not candidates:
        fail(409, 'No verified driver is available for this vehicle and time.')
    p = candidates[0]
    row = Booking(user_id=user.id, provider_id=p.id, pickup=body.pickup.strip(), destination=body.destination.strip(),
                  ride_date=body.ride_date, ride_time=clock, ride_type=body.ride_type, seats=body.seats,
                  payment_method=body.payment_method, notes=body.notes, status='pending',
                  distance_km=route.distance_km, total_fare=round(route.distance_km * p.fare_per_km, 2))
    db.add(row)
    db.flush()
    t = Trip(
        id=row.id,
        booked_for=body.booked_for,
        language=body.ride_language,
        vehicle=body.vehicle_type
    )
    t.plan = [[p.lat, p.lon] for p in route.geometry]
    db.add(t)
    db.commit()
    return summary(db, row, t)


def pin_for(t):
    digest = hmac.digest(SECRET_KEY.encode(), f'pickup-pin:{t.id}:{t.nonce}'.encode(), 'sha256')
    return f'{int.from_bytes(digest[:8], "big") % 10000:04}'


def summary(db, b, t, *, rider=False):
    driver = db.get(Provider, b.provider_id)
    person = db.get(User, driver.user_id)
    passenger = db.get(User, b.user_id)
    data = {key: getattr(b, key) for key in ('id','provider_id','pickup','destination','ride_date','ride_time',
            'ride_type','seats','payment_method','status','distance_km','total_fare')}
    data.update(driver_name=person.full_name, rider_name=passenger.full_name, vehicle_name=(t.vehicle if t else None) or driver.vehicle_type,
                booked_for=t.booked_for if t else 'self', ride_language=t.language if t else '', managed=bool(t),
                accepted_at=t.accepted_at if t else None, started_at=t.started_at if t else None,
                pin_locked=bool(t and t.attempts >= 5))
    if rider and b.status == 'accepted' and t and t.nonce and t.attempts < 5:
        data['pickup_pin'] = pin_for(t)
    return data


def access(db, rid, user, only=None):
    b, t = db.get(Booking, rid), db.get(Trip, rid)
    if not b or not t:
        fail(404, 'Trip not found.')
    roles = set()
    if b.user_id == user.id:
        roles.add('rider')
    if db.get(Provider, b.provider_id).user_id == user.id:
        roles.add('driver')
    if user.role == 'admin':
        roles.add('admin')
    if not roles or (only and only not in roles):
        fail(404, 'Trip not found.')
    return b, t, 'driver' if 'driver' in roles else 'rider' if 'rider' in roles else 'admin'


@router.get('/list/{side}')
def listing(side: Literal['rider','driver','admin'], response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = select(Booking).order_by(Booking.id.desc())
    if side == 'rider':
        q = q.where(Booking.user_id == user.id)
    elif side == 'driver':
        q = q.join(Provider).where(Provider.user_id == user.id)
    elif user.role != 'admin':
        fail(403, 'Administrator access required.')
    response.headers['Cache-Control'] = 'no-store'
    return [summary(db, b, db.get(Trip, b.id), rider=side == 'rider') for b in db.scalars(q).all()]


@router.post('/{rid:int}/decision')
def decision(rid: int, body: Decision, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    b, t, _ = access(db, rid, user, 'driver')
    if b.status != 'pending':
        fail(409, 'This request has already been processed.')
    if body.status == 'accepted':
        p = db.get(Provider, b.provider_id)
        if not p.verified or not p.available or not db.get(DriverLicence, p.id):
            fail(403, 'An approved, online driver is required.')
        if datetime.fromisoformat(f'{b.ride_date}T{b.ride_time}').replace(tzinfo=IST) < datetime.now(IST) - timedelta(minutes=30):
            fail(409, 'This request has expired; ask the rider to rebook.')
        t.nonce, t.accepted_at = secrets.token_hex(16), time()
    b.status = body.status
    db.commit()
    return summary(db, b, t)


@router.post('/{rid:int}/start')
def start(rid: int, body: Pin, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    b, t, _ = access(db, rid, user, 'driver')
    if b.status != 'accepted':
        fail(409, 'Only an accepted trip can start.')
    if t.attempts >= 5:
        fail(423, 'Pickup PIN is locked. Ask the rider to cancel and rebook.')
    if not hmac.compare_digest(body.pin, pin_for(t)):
        t.attempts += 1
        left = 5 - t.attempts
        db.commit()
        fail(422 if left else 423, f'Incorrect PIN. {left} attempts left.' if left else 'PIN locked after five incorrect attempts.')
    p = db.get(Provider, b.provider_id)
    if not p.verified or not db.get(DriverLicence, p.id):
        fail(403, 'Driver approval is required to start this trip.')
        if db.scalar(select(Booking.id).where(Booking.provider_id == b.provider_id, Booking.status == 'in_progress').limit(1)):
            fail(409, 'End the current ride first.')

    if not t.plan:
        t.plan = [[p.lat, p.lon] for p in route_for(b).geometry]

    t.started_at, t.nonce, b.status = time(), None, 'in_progress'
    db.commit()
    return summary(db, b, t)


def gps_state(t, at):
    elapsed = at - (t.last_at or t.started_at)
    return 'disconnected' if elapsed >= 90 else 'delayed' if elapsed >= 30 else 'waiting' if not t.last_at else 'off_route' if t.off else 'live'


def last(t):
    return t.path[-1][:2] if t.path else None


def add_incident(db, t, kind, actor='system', number=None):
    if actor == 'system' and db.scalar(select(TripIncident.id).where(TripIncident.trip_id == t.id,
            TripIncident.kind == kind, TripIncident.resolution.is_(None)).limit(1)):
        return
    db.add(TripIncident(trip_id=t.id, kind=kind, actor=actor, number=number, at=time(), position=last(t)))


def resolve_signal(db, t, kind, message):
    for i in db.scalars(select(TripIncident).where(TripIncident.trip_id == t.id, TripIncident.kind == kind,
                                                 TripIncident.resolution.is_(None))):
        i.resolution = message
        i.status = 'resolved'


def watch(db):
    lock(db)
    for t in db.scalars(select(Trip).join(Booking).where(Booking.status == 'in_progress')):
        if gps_state(t, time()) == 'disconnected':
            add_incident(db, t, 'gps_lost')
        if t.share_until and time() >= t.share_until:
            t.share_hash = t.share_until = None
    db.commit()


def distance_to_plan(lat, lon, plan):
    scale = math.cos(math.radians(lat)) * 111195
    xy = [((b-lon)*scale, (a-lat)*111195) for a,b in plan]
    def gap(a, b):
        dx, dy = b[0]-a[0], b[1]-a[1]
        f = max(0, min(1, -(a[0]*dx+a[1]*dy)/(dx*dx+dy*dy or 1)))
        return math.hypot(a[0]+dx*f, a[1]+dy*f)
    return min(gap(a,b) for a,b in zip(xy, xy[1:])) if len(xy) > 1 else None


@router.post('/{rid:int}/gps', status_code=204)
def gps(rid: int, body: Fix, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    b, t, _ = access(db, rid, user, 'driver')
    if b.status != 'in_progress':
        fail(409, 'GPS is closed for this trip.')
    at = time()
    if not at-30 <= body.recorded_at <= at+10:
        fail(422, 'GPS reading is stale or the device clock is incorrect.')
    if t.path and (body.recorded_at <= t.path[-1][2] or at - t.last_at < 4):
        return Response(status_code=204)
    if gps_state(t, at) == 'disconnected':
        add_incident(db, t, 'gps_lost')
        db.flush()
    t.path = (t.path + [[body.lat, body.lon, body.recorded_at]])[-720:]
    t.last_at = at
    resolve_signal(db, t, 'gps_lost', 'GPS signal restored')
    gap = distance_to_plan(body.lat, body.lon, t.plan)
    if body.accuracy > 75:
        t.off_count = 0
    elif gap is not None and gap > 150:
        t.off_count += 1
        if t.off_count >= 3 and not t.off:
            t.off = True
            add_incident(db, t, 'off_route')
    else:
        t.off_count, t.off = 0, False
        resolve_signal(db, t, 'off_route', 'Vehicle returned to the planned route')
    db.commit()
    return Response(status_code=204)


def tracking(t, shared=False):
    data = dict(state=gps_state(t, time()), last=last(t), last_at=t.last_at)
    if not shared:
        data.update(plan=t.plan, path=[p[:2] for p in t.path], share_active=bool(t.share_until and t.share_until > time()))
    return data

@router.get('/{rid:int}/planned-route')
def planned_route(
    rid: int,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    b, t, role = access(db, rid, user)

    if b.status not in ('pending', 'accepted', 'in_progress'):
        fail(409, 'Planned route is no longer available.')

    if not t.plan:
        fail(404, 'No saved route available.')

    response.headers['Cache-Control'] = 'no-store'

    return {
        'plan': t.plan,
        'pickup': b.pickup,
        'destination': b.destination,
        'distance_km': b.distance_km,
        'total_fare': b.total_fare
    }
@router.get('/{rid:int}/track')
def track(rid: int, response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    b, t, role = access(db, rid, user)
    if b.status != 'in_progress':
        fail(409, 'Live tracking is closed for this trip.')
    response.headers['Cache-Control'] = 'no-store'
    data = tracking(t)
    data['side'] = role
    view = summary(db, b, t)
    data['trip'] = {k: view[k] for k in ('driver_name', 'rider_name', 'destination', 'vehicle_name')}
    return data


@router.get('/{rid:int}/contacts')
def contacts(rid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    b, _, role = access(db, rid, user)
    if b.status != 'in_progress' and role != 'admin':
        fail(409, 'Trip contacts are closed.')
    return {'rider': db.get(User, b.user_id).phone if role in ('driver','admin') else None,
            'driver': db.get(User, db.get(Provider, b.provider_id).user_id).phone if role in ('rider','admin') else None}


def share_participant(db, rid, user):
    b, t, role = access(db, rid, user)
    if user.role == 'admin' or role not in ('rider', 'driver'):
        fail(404, 'Trip not found.')
    return b, t


class ShareOptions(BaseModel):
    include_route: bool = False


def share_digest(token, *, include_route=False):
    # Scope is bound to the stored digest without a schema change. Existing position links still work.
    return hashlib.sha256((('route:' if include_route else '') + token).encode()).hexdigest()


@router.post('/{rid:int}/share')
def share(rid: int, response: Response, body: ShareOptions | None = None,
          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    b, t = share_participant(db, rid, user)
    if b.status != 'in_progress':
        fail(409, 'Only an in-progress ride can be shared.')
    include_route = bool(body and body.include_route)
    if include_route and len(t.plan) < 2:
        fail(409, 'No planned route is available to share.')
    token = secrets.token_urlsafe(32)
    t.share_hash, t.share_until = share_digest(token, include_route=include_route), time() + 3600
    db.commit()
    response.headers['Cache-Control'] = 'no-store'
    return {'token': token, 'expires_at': t.share_until, 'include_route': include_route}


@router.delete('/{rid:int}/share', status_code=204)
def revoke(rid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    b, t = share_participant(db, rid, user)
    if b.status != 'in_progress':
        fail(409, 'Only an in-progress ride can be shared.')
    t.share_hash = t.share_until = None
    db.commit()
    return Response(status_code=204)


class ShareKey(BaseModel):
    token: str = Field(pattern=r'^[A-Za-z0-9_-]{43}$')


@router.post('/shared')
def shared(body: ShareKey, response: Response, db: Session = Depends(get_db)):
    route_digest = share_digest(body.token, include_route=True)
    t = db.scalar(select(Trip).join(Booking).where(Trip.share_hash.in_((share_digest(body.token), route_digest)),
                   Trip.share_until > time(), Booking.status == 'in_progress'))
    if not t:
        fail(404, 'This share has expired or was stopped.')
    response.headers['Cache-Control'] = 'no-store'
    data = tracking(t, shared=True)
    if t.share_hash == route_digest:
        data.update(plan=t.plan, path=[p[:2] for p in t.path])
    return data


@router.post('/{rid:int}/helpline', status_code=204)
def helpline(rid: int, body: Helpline, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    b, t, role = access(db, rid, user)
    if b.status != 'in_progress' or role not in ('rider','driver'):
        fail(403, 'In-trip helpline logging is restricted to participants.')
    previous = db.scalar(select(TripIncident.id).where(TripIncident.trip_id == rid, TripIncident.actor == role,
                           TripIncident.number == body.number, TripIncident.at > time()-5).limit(1))
    if not previous:
        add_incident(db, t, 'helpline_tap', role, body.number)
    db.commit()
    return Response(status_code=204)


@router.post('/{rid:int}/end')
def end(rid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lock(db)
    b, t, _ = access(db, rid, user, 'driver')
    if b.status != 'in_progress':
        fail(409, 'Only an in-progress ride can end.')
    b.status, t.ended_at = 'completed', time()
    t.share_hash = t.share_until = None
    # Retain booking/fare/history and incident evidence, not a complete location trail.
    t.path, t.plan, t.last_at = [], [], None
    for kind in ('gps_lost','off_route'):
        resolve_signal(db, t, kind, 'Trip ended')
    db.commit()
    return summary(db, b, t)


@router.get('/incidents')
def incidents(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    return [{k: getattr(i,k) for k in ('id','trip_id','kind','actor','number','at','position','status','resolution')}
            for i in db.scalars(select(TripIncident).order_by(TripIncident.id.desc()))]


@router.patch('/incidents/{iid:int}')
def incident_status(iid: int, body: IncidentStatus, db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    lock(db)
    i = db.get(TripIncident, iid)
    if not i:
        fail(404, 'Incident not found.')
    if i.status == 'resolved':
        fail(409, 'This incident is already resolved.')
    i.status = body.status
    if body.status == 'resolved':
        i.resolution = 'Resolved by administrator'
    db.commit()
    return {'status': i.status}


def decoded_image(value):
    try:
        raw = base64.b64decode(value, validate=True)
        if not 0 < len(raw) <= 2_000_000:
            raise ValueError()
        with Image.open(BytesIO(raw), formats=('JPEG','PNG','WEBP')) as img:
            if img.width * img.height > 20_000_000:
                raise ValueError()
            img.thumbnail((1800, 1800))
            output = BytesIO()
            img.convert('RGB').save(output, 'JPEG', quality=85)
            return output.getvalue()
    except (ValueError, OSError, binascii.Error, Image.DecompressionBombError):
        fail(422, 'Choose a valid JPEG, PNG or WebP under 2 MB.')
