from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt

app = Flask(__name__)
app.secret_key = "kunci_rahasia_flask"

# ============================
# KONFIGURASI DATABASE
# ============================

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)


# ============================
# MODEL DATABASE
# ============================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Guru(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama_guru = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class QuizProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_email = db.Column(db.String(150), nullable=False)
    stage = db.Column(db.Integer, nullable=False)
    score = db.Column(db.Integer, nullable=False)
    passed = db.Column(db.Boolean, default=False)
    time_taken = db.Column(db.Integer, default=0)


class TebakProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_email = db.Column(db.String(150), nullable=False)
    stage = db.Column(db.Integer, nullable=False)
    score = db.Column(db.Integer, nullable=False)
    passed = db.Column(db.Boolean, default=False)
    time_taken = db.Column(db.Integer, default=0)


class MatchingProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_email = db.Column(db.String(150), nullable=False)
    stage = db.Column(db.Integer, nullable=False)
    score = db.Column(db.Integer, nullable=False)
    passed = db.Column(db.Boolean, default=False)
    time_taken = db.Column(db.Integer, default=0)


class Leaderboard(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    total_score = db.Column(db.Integer, default=0)
    last_updated = db.Column(
        db.DateTime,
        default=db.func.current_timestamp()
    )


with app.app_context():
    db.create_all()


# ============================
# FUNGSI LOGIKA LEADERBOARD
# ============================

def update_leaderboard_logic():

    users = User.query.all()

    for user in users:

        score_quiz = db.session.query(
            db.func.sum(QuizProgress.score)
        ).filter_by(
            user_email=user.email,
            passed=True
        ).scalar() or 0

        score_tebak = db.session.query(
            db.func.sum(TebakProgress.score)
        ).filter_by(
            user_email=user.email,
            passed=True
        ).scalar() or 0

        score_match = db.session.query(
            db.func.sum(MatchingProgress.score)
        ).filter_by(
            user_email=user.email,
            passed=True
        ).scalar() or 0

        total = score_quiz + score_tebak + score_match

        entry = Leaderboard.query.filter_by(
            email=user.email
        ).first()

        if entry:

            entry.total_score = total
            entry.username = user.username
            entry.last_updated = db.func.current_timestamp()

        else:

            db.session.add(
                Leaderboard(
                    username=user.username,
                    email=user.email,
                    total_score=total
                )
            )

    db.session.commit()


# ============================
# AUTHENTICATION
# ============================

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(
            user.password, password
        ):

            session.update({
                "user": email,
                "username": user.username,
                "role": "siswa"
            })

            return redirect(url_for("home"))

        guru = Guru.query.filter_by(email=email).first()

        if guru and bcrypt.check_password_hash(
            guru.password, password
        ):

            session.update({
                "user": email,
                "username": guru.nama_guru,
                "role": "guru"
            })

            return redirect(url_for("halaman_guru"))

        return render_template(
            "base.html",
            error="Email atau Password salah!"
        )

    return render_template("base.html")


@app.route("/sign", methods=["GET", "POST"])
def sign():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if User.query.filter_by(email=email).first() or Guru.query.filter_by(email=email).first():
            return render_template("pages/signup.html", error="Email sudah terdaftar!")

        hashed = bcrypt.generate_password_hash(password).decode("utf-8")
        db.session.add(User(username=username, email=email, password=hashed))
        db.session.commit()
        return redirect(url_for("login"))

    return render_template("pages/signup.html")


@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ============================
# DASHBOARD GURU
# ============================

@app.route("/guru")
def halaman_guru():

    if "user" not in session or session.get("role") != "guru":
        return "Akses Ditolak!", 403

    semua_siswa = User.query.all()
    statistik_siswa = []

    for siswa in semua_siswa:

        q = QuizProgress.query.filter_by(
            user_email=siswa.email,
            passed=True
        ).all()

        t = TebakProgress.query.filter_by(
            user_email=siswa.email,
            passed=True
        ).all()

        m = MatchingProgress.query.filter_by(
            user_email=siswa.email,
            passed=True
        ).all()

        statistik_siswa.append({
            "username": siswa.username,
            "email": siswa.email,
            "quiz": max([i.stage for i in q]) if q else 0,
            "tebak": max([i.stage for i in t]) if t else 0,
            "match": max([i.stage for i in m]) if m else 0,
            "score": sum([i.score for i in q + t + m]),
            "time": sum([i.time_taken for i in q + t + m])
        })

    return render_template(
        "pages/guru.html",
        statistik=statistik_siswa
    )


@app.route("/api/leaderboard_data")
def leaderboard_data():

    update_leaderboard_logic()

    top = Leaderboard.query.order_by(
        Leaderboard.total_score.desc()
    ).limit(10).all()

    return jsonify([
        {
            "username": p.username,
            "email": p.email,
            "total_score": p.total_score
        }
        for p in top
    ])


# ============================
# PROGRESS & GAME LOGIC
# ============================

@app.route("/home")
def home():

    if "user" not in session:
        return redirect(url_for("login"))

    e = session["user"]

    q = QuizProgress.query.filter_by(
        user_email=e,
        passed=True
    ).all()

    t = TebakProgress.query.filter_by(
        user_email=e,
        passed=True
    ).all()

    m = MatchingProgress.query.filter_by(
        user_email=e,
        passed=True
    ).all()

    return render_template(
        "pages/home.html",
        max_stage_quiz=max([i.stage for i in q]) if q else 0,
        score_quiz=sum([i.score for i in q]),
        max_stage_tebak=max([i.stage for i in t]) if t else 0,
        score_tebak=sum([i.score for i in t]),
        max_stage_matching=max([i.stage for i in m]) if m else 0,
        score_match=sum([i.score for i in m]),
        total_detik=sum([i.time_taken for i in q + t + m])
    )


@app.route("/api/submit_quiz", methods=["POST"])
def submit_quiz():

    if "user" not in session:
        return jsonify({"status": "error"}), 401

    data = request.get_json()

    g_name = data.get("game_name")
    stage = data.get("stage")
    score = data.get("score")
    total = data.get("total_soal")
    time = data.get("time_taken", 0)

    is_passed = (
        score > 0
        if g_name in ["tebak", "matching"]
        else score >= (total / 2)
    )

    Model = {
        "quiz": QuizProgress,
        "tebak": TebakProgress,
        "matching": MatchingProgress
    }.get(g_name)

    if Model is None:

        return jsonify({
            "status": "error",
            "message": "Game tidak valid"
        }), 400

    exist = Model.query.filter_by(
        user_email=session["user"],
        stage=stage
    ).first()

    if exist:

        if score > exist.score or (
            is_passed and not exist.passed
        ):

            exist.score = score
            exist.passed = is_passed
            exist.time_taken = time

    else:

        db.session.add(
            Model(
                user_email=session["user"],
                stage=stage,
                score=score,
                passed=is_passed,
                time_taken=time
            )
        )

    db.session.commit()

    update_leaderboard_logic()

    return jsonify({
        "status": "success",
        "passed": is_passed
    })


# ============================
# ROUTES NAVIGASI GAME
# ============================

@app.route("/game")
def game():

    if "user" not in session:
        return redirect(url_for("login"))

    u_t = QuizProgress.query.filter_by(
        user_email=session["user"],
        stage=5,
        passed=True
    ).first()

    u_m = TebakProgress.query.filter_by(
        user_email=session["user"],
        stage=9,
        passed=True
    ).first()

    return render_template(
        "pages/game.html",
        unlock_tebak=bool(u_t),
        unlock_matching=bool(u_m)
    )


@app.route("/quiz")
def quiz():

    if "user" not in session:
        return redirect(url_for("login"))

    p = QuizProgress.query.filter_by(
        user_email=session["user"],
        passed=True
    ).all()

    return render_template(
        "pages/quiz.html",
        max_stage=max([i.stage for i in p]) + 1 if p else 1
    )


@app.route("/tebak_gambar")
def tebak_gambar():

    if "user" not in session:
        return redirect(url_for("login"))

    p = TebakProgress.query.filter_by(
        user_email=session["user"],
        passed=True
    ).all()

    return render_template(
        "pages/tebak_gambar.html",
        max_stage=max([i.stage for i in p]) + 1 if p else 1
    )


@app.route("/matching")
def matching():

    if "user" not in session:
        return redirect(url_for("login"))

    p = MatchingProgress.query.filter_by(
        user_email=session["user"],
        passed=True
    ).all()

    return render_template(
        "pages/matching.html",
        max_stage=max([i.stage for i in p]) + 1 if p else 1
    )


@app.route("/leaderboard")
def leaderboard():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("pages/leaderboard.html")


# ============================
# DYNAMIC ROUTES GAME 1-10
# ============================

for idx in range(1, 11):

    app.add_url_rule(
        f"/quiz_{idx}",
        f"quiz_{idx}",
        view_func=lambda num=idx:
        render_template(f"pages/quiz_{num}.html")
        if "user" in session
        else redirect(url_for("login"))
    )

    app.add_url_rule(
        f"/tebak_gambar_{idx}",
        f"tebak_gambar_{idx}",
        view_func=lambda num=idx:
        render_template(f"pages/tebak_gambar_{num}.html")
        if "user" in session
        else redirect(url_for("login"))
    )

    app.add_url_rule(
        f"/matching_{idx}",
        f"matching_{idx}",
        view_func=lambda num=idx:
        render_template(f"pages/matching_{num}.html")
        if "user" in session
        else redirect(url_for("login"))
    )


# ============================
# MATERI LAHAN BASAH ROUTES
# ============================

materis = [

    "materi",
    "profil",

    # =========================
    # EKOSISTEM RAWA
    # =========================
    "rawa",
    "flora_rawa",
    "fauna_rawa",

    # =========================
    # EKOSISTEM GAMBUT
    # =========================
    "gambut",
    "flora_gambut",
    "fauna_gambut",

    # =========================
    # EKOSISTEM MANGROVE
    # =========================
    "mangrove",
    "flora_mangrove",
    "fauna_mangrove",

    # =========================
    # EKOSISTEM LAHAN BASAH BUATAN
    # =========================
    "buatan",
    "flora_buatan",
    "fauna_buatan",
    "fungsi_buatan",
    "contoh_buatan",

    # =========================
    # DETAIL FLORA RAWA
    # =========================
    "detail_purun_tikus",
    "detail_pohon_galam",
    "detail_teratai",
    "detail_enceng_gondok",
    "detail_kangkung_rawa",
    "detail_hydrilla",

    # =========================
    # DETAIL FAUNA RAWA
    # =========================
    "detail_burung_belibis",
    "detail_ikan_papuyu",
    "detail_ikan_gabus",
    "detail_biawak_air",
    "detail_ikan_sepat_rawa",
    "detail_kerbau_rawa",

    # =========================
    # DETAIL FLORA GAMBUT
    # =========================
    "detail_belangeran",
    "detail_jelutung",
    "detail_kayu_bulan",
    "detail_meranti",
    "detail_punak",
    "detail_ramin",

    # =========================
    # DETAIL FAUNA GAMBUT
    # =========================
    "detail_buaya_sinyulong",
    "detail_lutung_merah",
    "detail_orangutan",
    "detail_beruang_madu",
    "detail_macan_dahan",
    "detail_musang_air",

    # =========================
    # DETAIL FLORA MANGROVE
    # =========================
    "detail_api_api",
    "detail_bakau",
    "detail_pedada",
    "detail_tancang",
    "detail_nipah",
    "detail_tengar",

    # =========================
    # DETAIL FAUNA MANGROVE
    # =========================
   "detail_bekantan",
   "detail_ikan_gelodok",
   "detail_buaya_muara",
   "detail_kepiting_bakau",
   "detail_elang_bondol",
   "detail_burung_kingfisher",

    # =========================
    # DETAIL FLORA LAHAN BASAH BUATAN
    # =========================
    "detail_kayu_apu_buatan",
    "detail_kiambang_buatan",
    "detail_bambu_air_buatan",
    "detail_genjer_buatan",
    "detail_azolla_buatan",
    "detail_papirus_air_buatan",
       
    # =========================
    # DETAIL FAUNA LAHAN BASAH BUATAN
    # =========================
    "detail_ikan_nila_buatan",
    "detail_ikan_lele_buatan",
    "detail_ikan_mas_buatan",
    "detail_katak_sawah_buatan",
    "detail_burung_kuntul_buatan",
    "detail_keong_mas_buatan",
    ]


# ============================
# REGISTER ROUTES MATERI
# ============================

# dict.fromkeys() mencegah endpoint ganda.
# Contohnya detail_biawak_air dan detail_lutung_merah
# yang digunakan pada lebih dari satu kelompok materi.

for m in dict.fromkeys(materis):

    app.add_url_rule(
        f"/{m}",
        m,
        view_func=lambda page=m:
        render_template(f"pages/{page}.html")
        if "user" in session
        else redirect(url_for("login"))
    )


# ============================
# RUN APPLICATION
# ============================

if __name__ == "__main__":
    app.run(debug=True)