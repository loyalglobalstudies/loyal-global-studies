from flask import Flask, render_template, abort, send_from_directory

app = Flask(__name__)


# LOYAL_BATCH_PASSWORD_LOCK_V1
import os
import re
import secrets
from datetime import timedelta
from flask import request, redirect, url_for, session
from werkzeug.security import check_password_hash
from batch_passwords import BATCH_PASSWORD_HASHES

app.secret_key = os.environ.get("LOYAL_SECRET_KEY") or secrets.token_hex(32)
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=3650)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("LOYAL_COOKIE_SECURE", "0") == "1"
)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

def loyal_batch_key(path):
    if path in (
        "/batches/bihar-stet-full-exam.html",
        "/batches/bihar-stet-2024-practice.html",
        "/static/legacy/bihar-stet-full-exam.html",
        "/static/legacy/bihar-stet-2024-practice.html",
    ):
        return "bihar-stet"

    if re.fullmatch(
        r"/batches/upsssc-pet-(2021|2022|2023|2024|2025)\.html",
        path
    ):
        return "upsssc-pet"

    if re.fullmatch(
        r"/static/legacy/pet(2021|2022|2023|2024|2025)\.html",
        path
    ):
        return "upsssc-pet"

    if path.startswith("/batches/"):
        slug = path[len("/batches/"):].strip("/")
        if slug in BATCH_PASSWORD_HASHES:
            return slug

    return None

@app.before_request
def loyal_protect_batch_pages():
    key = loyal_batch_key(request.path)
    if key is None:
        return None

    unlocked = session.get("loyal_unlocked_batches", [])
    if key not in unlocked:
        return redirect(url_for(
            "loyal_batch_password",
            batch_key=key,
            next=request.path
        ))

    enrolled = set(session.get("loyal_enrolled_batches", []))
    enrolled.add(key)
    session["loyal_enrolled_batches"] = sorted(enrolled)
    return None

@app.route("/batch-login/<batch_key>", methods=["GET", "POST"])
def loyal_batch_password(batch_key):
    if batch_key not in BATCH_PASSWORD_HASHES:
        abort(404)

    next_url = request.args.get("next", "/")
    if not next_url.startswith("/batches/") or next_url.startswith("//"):
        next_url = "/"

    csrf = session.get("loyal_batch_csrf")
    if not csrf:
        csrf = secrets.token_urlsafe(32)
        session["loyal_batch_csrf"] = csrf

    error = ""
    if request.method == "POST":
        submitted_csrf = request.form.get("csrf_token", "")

        if not secrets.compare_digest(submitted_csrf, csrf):
            error = "Session expired. Refresh and try again."
        elif check_password_hash(
            BATCH_PASSWORD_HASHES[batch_key],
            request.form.get("password", "")
        ):
            unlocked = set(session.get("loyal_unlocked_batches", []))
            unlocked.add(batch_key)
            session["loyal_unlocked_batches"] = sorted(unlocked)
            session.permanent = True
            return redirect(next_url)
        else:
            error = "गलत पासवर्ड। कृपया दोबारा प्रयास करें।"

    batch = next((b for b in BATCHES if b["slug"] == batch_key), None)
    batch_name = batch["name"] if batch else batch_key

    return render_template(
        "batch_password.html",
        batch_name=batch_name,
        error=error,
        csrf_token=csrf
    )


# LOYAL_SECURITY_HEADERS_V1
@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = (
        "strict-origin-when-cross-origin"
    )
    response.headers["Content-Security-Policy-Report-Only"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self' data: https:; "
        "font-src 'self' data:; "
        "connect-src 'self'; "
        "frame-src https://www.youtube-nocookie.com; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )
    return response



BATCHES = [
    {
        "slug": "bihar-stet",
        "name": "Bihar STET",
        "description": "Hindi-medium practice tests and exam preparation.",
        "category": "Teaching Exams"
    },
    {
        "slug": "upsssc-pet",
        "name": "UPSSSC PET",
        "description": "General Studies and PET exam practice.",
        "category": "State Exams"
    },
    {
        "slug": "rrb-ntpc-rajdhani",
        "name": "RRB NTPC Rajdhani",
        "description": "Railway exam preparation and batch information.",
        "category": "Railway Exams"
    },
    {
        "slug": "python-course",
        "name": "Python Programming",
        "description": "Learn Python programming step by step.",
        "category": "Computer Courses"
    },
    {
        "slug": "rrb-station-master-rail-nayak",
        "name": "RRB Station Master — रेल नायक",
        "description": "Online Hindi Medium Railway Batch 2026.",
        "category": "Railway Exams"
    },
    {
        "slug": "upsc-3-year-foundation",
        "name": "UPSC (3 Year) Foundation Batch — Hindi Medium",
        "description": "Three-year Hindi-medium UPSC Civil Services foundation course.",
        "category": "UPSC"
    },
    {
        "slug": "uppsc-ro-aro-2026",
        "name": "UPPSC RO/ARO 2026 — Pre + Mains Foundation",
        "description": "Prelims and Mains foundation preparation for UPPSC RO/ARO.",
        "category": "State Exams"
    },
    {
        "slug": "bpsc-tre-4",
        "name": "BPSC TRE 4.0 — Class 9–10 & 11–12",
        "description": "Bilingual Bihar teacher recruitment exam preparation.",
        "category": "Teaching Exams"
    },
    {
        "slug": "coding-web-development-earners",
        "name": "Coding & Web Development",
        "description": "Coding and web development course with certification.",
        "category": "Skill Development"
    },
    {
        "slug": "mobile-video-editing-ai-earners",
        "name": "Mobile Video Editing with AI",
        "description": "Mobile video editing course with AI tools and certification.",
        "category": "Skill Development"
    },
    {
        "slug": "nda-1-2027-target-dehradun",
        "name": "NDA-1 2027 Target Batch (Dehradun Offline)",
        "description": "NDA-1 2027 offline bilingual target batch at Dehradun centre.",
        "category": "Defence Exams"
    },
    {
        "slug": "up-tgt-udan-science",
        "name": "UP TGT उड़ान बैच (SCIENCE)",
        "description": "Physics, Biology, Computer and Geography preparation.",
        "category": "Teaching Exams"
    },

    {
        "slug": "army-gd-tradesman",
        "name": "Army GD & Tradesman Batch",
        "description": "Army GD और Tradesman परीक्षा की bilingual online batch information.",
        "category": "Defence Exams"
    },
    {
        "slug": "stylish-photo-pose",
        "name": "Stylish Photo Pose Batch",
        "description": "Best Photo Poses, Stylish Attitude और Professional Look सीखें।",
        "category": "Creative Skills"
    },
    {
        "slug": "biology-foundation-4-amrita",
        "name": "Biology Foundation Batch 4.0 — Amrita Ma’am",
        "description": "Live bilingual Biology foundation batch with 5 free mock tests.",
        "category": "Teaching Exams"
    },
    {
        "slug": "upsc-crash-course-2026",
        "name": "UPSC Crash Course 2026 — LOYAL Global Studies",
        "description": "UPSC Crash Course 2026 की जानकारी और अध्ययन सामग्री।",
        "category": "UPSC"
    },
    {
        "slug": "up-si-2026-27",
        "name": "UP SI 2026–27 Offline Batch — Prayagraj",
        "description": "Offline Hindi-medium UP SI preparation. Fee ₹6,500.",
        "category": "State Exams"
    },
    {
        "slug": "economics-foundation",
        "name": "Economics Foundation by Khan Sir",
        "description": "Economics Foundation Batch. Fee ₹200.",
        "category": "UPSC"
    },
    {
        "slug": "history-foundation",
        "name": "History Foundation by Khan Sir",
        "description": "History Foundation Batch. Fee ₹200.",
        "category": "UPSC"
    },
    {
        "slug": "jee-2027-dropper-phase-2",
        "name": "JEE 2027 Dropper Yearlong Offline Batch — Phase II, Prayagraj",
        "description": "JEE 2027 Dropper Yearlong Batch. Offline bilingual classroom in Prayagraj.",
        "category": "Engineering Exams"
    },
    {
        "slug": "upsc-hindi-literature-optional",
        "name": "UPSC Hindi Literature Optional Paper — Online Batch",
        "description": "UPSC Hindi Literature Optional Paper preparation batch.",
        "category": "UPSC"
    },
    {
        "slug": "bpsc-73-foundation-11",
        "name": "73rd BPSC Foundation Batch 11 — Musallahpur",
        "description": "73rd BPSC Foundation Batch 11 for Prelims, Mains and Interview preparation.",
        "category": "State Exams"
    },
    {
        "slug": "upsc-foundation-2028-online",
        "name": "UPSC Foundation Batch 2028 — Hindi Medium (Online)",
        "description": "UPSC Foundation 2028 Hindi-medium online preparation for Prelims and Mains.",
        "category": "UPSC"
    },
    {
        "slug": "upsc-foundation-2028-offline-delhi",
        "name": "UPSC Pre + Mains Foundation Batch 2028 — Hindi Medium",
        "description": "UPSC Prelims and Mains Foundation Batch 2028, offline Azadpur centre.",
        "category": "UPSC"
    },
    {
        "slug": "sbi-po-clerk-target-2026",
        "name": "SBI PO/Clerk (Pre + Mains) Target Batch 2026",
        "description": "Bilingual SBI PO and Clerk Target Batch 2026.",
        "category": "Banking Exams"
    },
    {
        "slug": "super-tet-primary-2026",
        "name": "Super TET Primary Teacher Batch 2026",
        "description": "Super TET 2026 preparation for Primary Teacher recruitment.",
        "category": "Teaching Exams"
    },
    {
        "slug": "rrb-group-d-rail-sarthi-2026",
        "name": "RRB Group D — रेल सारथी बैच 2026",
        "description": "RRB Group D Rail Sarthi Batch 2026, Hindi-medium railway preparation.",
        "category": "Railway Exams"
    },

    {
        'slug': 'indian-map-foundation',
        'name': 'Indian Map Foundation',
        'description': 'Indian Map Foundation. Hindi medium. Fee ₹200.',
        'category': 'UPSC',
    },
    {
        'slug': 'upsc-csat-module-2027',
        'name': 'UPSC CSAT Module 2027',
        'description': 'UPSC CSAT Module 2027 preparation. Fee ₹2,499.',
        'category': 'UPSC',
    },
    {
        'slug': 'biology-foundation',
        'name': 'Biology Foundation by Khan Sir',
        'description': 'Biology Foundation: Botany + Zoology. Fee ₹200.',
        'category': 'Teaching Exams',
    },
    {
        'slug': 'english-foundation-2026',
        'name': 'English Foundation by Ashutosh Tiwari Sir',
        'description': 'English Foundation Batch. Fee ₹599.',
        'category': 'Teaching Exams',
    },
    {
        'slug': 'mind-calculation',
        'name': 'Mind Calculation Batch',
        'description': 'Mind Calculation Batch. Fee ₹99.',
        'category': 'Creative Skills',
    },
    {
        'slug': 'up-constable-2026-27',
        'name': 'UP Constable 2026–27 Offline Batch — Prayagraj',
        'description': 'UP Constable offline preparation in Prayagraj. Fee ₹5,500.',
        'category': 'State Exams',
    },
    {
        'slug': 'world-map-recorded',
        'name': 'World Map by Khan Sir (Recorded)',
        'description': 'Recorded World Map Batch. Fee ₹200.',
        'category': 'UPSC',
    },
    {
        "slug": "psir-optional-hindi-medium",
        "name": "PSIR Optional – Hindi Medium",
        "description": "Political Science and International Relations optional course with test series and copy evaluation.",
        "category": "UPSC Optional"
    },
    {
        "slug": "history-optional-hindi-medium",
        "name": "History Optional – Hindi Medium",
        "description": "History Optional course in Hindi Medium with test series and copy evaluation.",
        "category": "UPSC Optional"
    },
    {
        'slug': 'rrb-group-d-2027',
        'name': 'RRB Group D 2027 – Ultima Batch',
        'description': 'Railway Group D 2027 online Hindi medium batch.',
        'category': 'Railway Exams',
    },
    {
        'slug': 'chemistry-foundation',
        'name': 'Chemistry Foundation – Hindi Medium',
        'description': 'Chemistry Foundation recorded batch.',
        'category': 'Foundation',
    },
    {
        'slug': 'physics-foundation-2026',
        'name': 'Physics Foundation 2026 – Hindi Medium',
        'description': 'Physics Foundation Hindi medium live batch.',
        'category': 'Foundation',
    },
    {
        'slug': 'upsc-prelims-crash-course-2027',
        'name': 'UPSC Prelims Crash Course 2027',
        'description': 'UPSC Prelims 2027 bilingual online crash course.',
        'category': 'UPSC',
    },
    {
        'slug': 'bpsc-aedo',
        'name': 'BPSC AEDO Batch – Hindi Medium',
        'description': 'BPSC AEDO Prelims and Mains Hindi medium online batch.',
        'category': 'Bihar Exams',
    },

]

@app.route("/")
def home():
    enrolled = set(session.get("loyal_enrolled_batches", []))
    enrolled_batches = [
        batch for batch in BATCHES
        if batch["slug"] in enrolled
    ]
    return render_template(
        "index.html",
        batches=BATCHES,
        enrolled_batches=enrolled_batches
    )

@app.route("/batches/upsssc-pet-<int:year>.html")
def pet_year_page(year):
    if year not in (2021, 2022, 2023, 2024, 2025):
        abort(404)

    filename = f"pet{year}.html"
    return send_from_directory("static/legacy", filename)



@app.route("/batches/bihar-stet-full-exam.html")
def bihar_stet_full_exam():
    return send_from_directory("static/legacy", "bihar-stet-full-exam.html")


@app.route("/batches/bihar-stet-2024-practice.html")
def bihar_stet_2024_practice():
    return send_from_directory("static/legacy", "bihar-stet-2024-practice.html")


@app.route("/my-batches")
def my_batches():
    enrolled = set(session.get("loyal_enrolled_batches", []))
    selected_batches = [b for b in BATCHES if b["slug"] in enrolled]
    return render_template("my_batches.html", batches=selected_batches)


@app.route("/batches/<slug>")
def batch_page(slug):
    batch = next((b for b in BATCHES if b["slug"] == slug), None)
    if batch is None:
        abort(404)
    return render_template("batches/" + slug + ".html", batch=batch)



@app.route("/sw.js")
def loyal_service_worker():
    response = send_from_directory(
        "static", "sw.js", mimetype="application/javascript"
    )
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Service-Worker-Allowed"] = "/"
    return response




@app.route("/.well-known/assetlinks.json")
def loyal_assetlinks():
    response = send_from_directory(
        "static/.well-known",
        "assetlinks.json",
        mimetype="application/json"
    )
    response.headers["Cache-Control"] = "public, max-age=3600"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
