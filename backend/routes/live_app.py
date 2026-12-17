"""Render the approved steps 1–2 as a same-origin, shared-backend application.
The original offline HTML stays unchanged. Anchors deliberately fail on drift.
"""
import re
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse, HTMLResponse, Response

router = APIRouter(include_in_schema=False)
frontend = Path(__file__).resolve().parents[2] / 'frontend'
assets = frontend / 'live'
HEADERS = {'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer',
           'Content-Security-Policy': "frame-ancestors 'self'; script-src 'self' 'unsafe-inline'; connect-src 'self'", 'X-Content-Type-Options': 'nosniff'}


@lru_cache(maxsize=1)
def live_html():
    html = (frontend / 'safeher-demo.html').read_text(encoding='utf-8')
    before = html.index('// Offline demo only. No request')
    end = html.index('</script>', before)
    html = html[:before] + html[end:]
    html = re.sub(r'<script>\(function\(\)\{function c\(\).*?</script>', '', html, flags=re.S)

    # The captured demo contained a hosting-provider analytics tag. It is unnecessary here.
    html = re.sub(r'<script\b[^>]*src="https://static\.cloudflareinsights\.com/[^>]*>\s*</script>', '', html)

    def swap(old, new, n=1):
        nonlocal html
        if html.count(old) < n:
            raise RuntimeError(f'Approved frontend changed; recheck the live adapter anchor: {old[:100]}')
        html = html.replace(old, new, n)

    swap('</head>', '<link rel="stylesheet" href="/app/trip.css"><link rel="stylesheet" href="/app/check-safety.css"></head>')
    swap('</body>', (assets / 'dialog.html').read_text(encoding='utf-8') + '<script src="/app/map-context.js"></script><script src="/app/facilities.js"></script><script src="/app/trip.js"></script></body>')
    swap('const API_BASE = "http://127.0.0.1:8000";', 'const API_BASE = "";')
    swap('const result = await call("/bookings/", {', 'const result = await call("/trips/match", {')
    swap('vehicle_id: p.vehicleId,', 'vehicle_type: LiveTrip.vehicleType(p.vehicleId), route_type: LiveTrip.selectedRouteType(),')
    swap('const rows = await call("/bookings/my-bookings");', 'const rows = await call("/trips/list/rider");')
    swap('vehicleId: b.vehicle_id,', 'vehicleId: b.vehicle_id, pickupPin: b.pickup_pin, pinLocked: b.pin_locked, managed: b.managed,')
    swap('return API.driverCall("/bookings/requests");', 'return API.driverCall("/trips/list/driver");')
    swap('`/bookings/${id}/status`,\n    "PATCH",', '`/trips/${id}/decision`,\n    "POST",')
    swap("${API.API_BASE}/providers/admin/${id}/licence", "${API.API_BASE}/providers/${id}/licence")
    swap('["pending", "accepted"].includes(b.status)\n  ).length', '["pending", "accepted", "in_progress"].includes(b.status)\n  ).length')
    swap('["pending","accepted"].includes(b.status)', '["pending","accepted","in_progress"].includes(b.status)')
    swap('<span>Demo driver matched</span>', '<span>Assigned driver</span>')
    swap('${b.status === "accepted" ? `<div><button class="btn btn-ghost btn-sm" onclick="TripGPS.view(${Number(b.id)})">Check driver location</button></div>` : ""}', '${LiveTrip.riderActions(b)}')
    swap('''${b.status === "accepted"
            ? `<button class="btn btn-soft btn-sm"
                onclick="Bookings.complete(${Number(b.id)})">
                Complete
               </button>` : ""}''', '')
    swap('ride.status === "accepted")) TripGPS.stop()', 'ride.status === "in_progress")) TripGPS.stop()')
    swap('''${b.status === "accepted" ? `<button class="btn btn-ghost" onclick="TripGPS.start(${Number(b.id)})">Start sharing live location</button>` : ""}''', '${LiveTrip.driverActions(b)}')
    swap('${b.status === "pending" ? `\n                  <button', '${b.managed && b.status === "pending" ? `\n                  <button')
    swap('const TripGPS={id:null, stop(){}, describe(){return \'No live driver tracking in this offline demo.\'},view(){toast(this.describe())},start(){toast(this.describe())}};', 'const TripGPS={get id(){return LiveTrip.gpsId()}, stop(){LiveTrip.stopGPS()}};')
    swap('  RideAlerts.poll();\n};', '};')
    swap('setInterval(() => RideAlerts.poll(), 15_000);', '')
    swap('document.addEventListener("visibilitychange", () => RideAlerts.poll());', '')
    swap('Demo booking created. Driver matched automatically.', 'Booking sent to the assigned driver.')
    swap('Demo application submitted. Licence not uploaded.', 'Application and licence sent for administrator review.')
    swap('Demo licence selected locally.', 'Licence submitted for review.')
    swap('Read-only view. The share expires when the ride ends or the rider stops sharing.', 'Read-only vehicle location. It expires after one hour, when the ride ends, or when either participant stops sharing.')
    swap('Choose a sample JPEG, PNG or WebP (up to 2 MB), or tap Use sample licence. Nothing is uploaded from this demo.', 'Choose a JPEG, PNG or WebP under 2 MB. Only administrators can open the submitted licence. Use a synthetic test image for local testing.')
    swap('Ride booking, driver applications and route safety in the original SafeHer layout. This demo does not verify identity or book real rides.', 'Shared ride booking, driver applications and route safety. No payments or emergency dispatch are provided.')
    swap('<option>Car</option><option>Scooter</option><option>Auto</option>', ''.join(f'<option>{v}</option>' for v in ('Auto','Bike','Scooter','Mini','Sedan','SUV','MPV')))
    swap('    const licenceImage = await DemoLicence.value();', '    await LiveTrip.ensureDeclaration();\n    const licenceImage = await DemoLicence.value();')
    swap('    await API.createBooking({vehicleId:', '    await LiveTrip.ensureDeclaration();\n    await API.createBooking({vehicleId:')
    swap('<div class="vehicle-heading">', '<div id="bookingRoutePanel" class="glass card-pad" style="margin:12px 0"><h3>Choose your route</h3><button type="button" class="btn btn-ghost" id="bookingFindRoutes">Find routes</button><p class="help" id="bookingRouteStatus" role="status">Enter pickup and destination, then find routes.</p><div id="bookingRouteOptions"></div><div id="bookingRouteMap" style="height:280px;display:none;margin-top:12px"></div></div><div class="vehicle-heading">')
    swap("route(){return DemoFleet.trip($('#bPickup').value,$('#bDrop').value);},", "route(){return LiveTrip.bookingRoute();},")
    swap('Use two listed landmarks or coordinates in the study area for a distance-based estimate.', 'Find and select a route to see a fare estimate.')
    swap('e.target.reset(); Pickup.reset();', 'LiveTrip.clearBookingRoutes(); e.target.reset(); Pickup.reset();')
    swap('5 km example · Demo rates only', 'Route distance required for a live quote')
    swap('The estimate uses the shortest available road distance. No fees, surge, or real charges in this demo.', 'Preview based on currently available per-kilometre rates. Your matched fare is saved at booking.')
    swap('No real payment is processed in this demo.', 'Payment preference only. No online payment is processed.')
    swap('${money(v.base)} <span>base</span> + ${money(v.km)}<span>/km</span>', '${LiveTrip.rateLabel(v)}')
    swap('${money(estimate(v,route.distance))}', '${LiveTrip.quote(v,route)}')
    swap('const value=money(estimate(v,route.distance));', 'const value=LiveTrip.quote(v,route);')
    swap("${route.isExample?'Example fare (5 km)':'Estimated fare'}</span><b>${v?DemoFleet.money(DemoFleet.estimate(v,route.distance)):'—'}", "Estimated fare</span><b>${v?LiveTrip.quote(v,route):'—'}")
    swap('<h3>Live monitoring</h3>', '<h3>Bookings &amp; live monitoring</h3><div class="ops-row"><button class="btn btn-ghost" onclick="LiveTrip.adminTab(\'bookings\')">Bookings</button><button class="btn btn-ghost" onclick="LiveTrip.adminTab(\'monitor\')">Live monitoring / incidents</button></div>')
    swap('Booking status refreshes every 10 seconds while this page is visible. A GPS position appears only after the assigned driver starts sharing on an accepted ride near pickup time.', 'Updates every five seconds while open. GPS becomes available after PIN verification and location permission.')
    # Keep nodes referenced by the original script but never show demo-only controls in /app/.
    html = re.sub(r'(<button[^>]*\bid="(?:demoLogin|demoFill|sampleLicence|sampleGPS)"[^>]*)(>)', r'\1 data-offline-only\2', html)
    # Keep the original demo and its assets intact; the live page uses the enhanced safety screen.
    safety_start = html.index('    <section class="page" id="page-safety">')
    safety_end = html.index('    <section class="page" id="page-admin">', safety_start)
    html = html[:safety_start] + (assets / 'check-safety.html').read_text(encoding='utf-8') + html[safety_end:]
    script_start = html.index('<script>// Browser equivalent of the repo')
    script_end = html.index('</script>', script_start) + len('</script>')
    html = html[:script_start] + (assets / 'check-safety-scripts.html').read_text(encoding='utf-8') + html[script_end:]
    swap('>Route Safety Map</button>', '>Check safety</button>')
    swap("'vidhan soudha':'vidhana soudha'})[k]", "'vidhan soudha':'vidhana soudha','shantinagar':'shantinagara ttmc','shanti nagar':'shantinagara ttmc','shivajinagar':'shivajinagar bus station','shivaji nagar':'shivajinagar bus station'})[k]")
    swap("'central bengaluru':[12.9716,77.5946]", "'central bengaluru':[12.9716,77.5946],'shantinagara ttmc':[12.954469,77.592434],'shivajinagar bus station':[12.983409,77.603104]")
    swap('id="bPickup" placeholder=', 'id="bPickup" list="local-landmarks" placeholder=')
    swap('id="bDrop" placeholder=', 'id="bDrop" list="local-landmarks" placeholder=')
    swap('More space for an easier ride.', 'An upgrade from Economy with added comfort.', n=3)
    swap('ಸುಲಭ ಪ್ರಯಾಣಕ್ಕಾಗಿ ಹೆಚ್ಚಿನ ಸ್ಥಳ.', 'ಇಕಾನಮಿಗಿಂತ ಹೆಚ್ಚು ಆರಾಮದಾಯಕ ಸವಾರಿ.')
    return html


@router.get('/app/')
def app_page():
    return HTMLResponse(live_html(), headers=HEADERS)


@router.get('/app/trip.css')
def css():
    return FileResponse(assets / 'trip.css', media_type='text/css', headers=HEADERS)


@router.get('/app/trip.js')
def js():
    return FileResponse(assets / 'trip.js', media_type='text/javascript', headers=HEADERS)


@router.get('/app/map-context.js')
def map_context_js():
    return FileResponse(assets / 'map-context.js', media_type='text/javascript', headers=HEADERS)


@lru_cache(maxsize=1)
def compressed_map_context():
    return (assets / 'safeher-map-context.json.gz').read_bytes()


@router.get('/app/map-context.json')
def map_context_json():
    # Same-origin, frozen public map data. No user location is passed to this endpoint.
    return Response(compressed_map_context(), media_type='application/json',
                    headers={**HEADERS, 'Content-Encoding': 'gzip', 'Cache-Control': 'public, max-age=86400'})


@router.get('/app/check-safety.css')
def check_safety_css():
    return FileResponse(assets / 'check-safety.css', media_type='text/css', headers=HEADERS)


@router.get('/app/facilities.js')
def facilities_js():
    return FileResponse(assets / 'facilities.js', media_type='text/javascript', headers=HEADERS)
