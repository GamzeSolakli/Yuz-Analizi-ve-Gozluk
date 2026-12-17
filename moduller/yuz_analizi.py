from pathlib import Path
from urllib.request import urlretrieve
import cv2
import mediapipe as mp
import numpy as np

MODEL_ADRESI = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task"

KILIT_INDEKSLER = {
    "alin_ustu": 10, "cene_ucu": 152, "sol_alin": 54, "sag_alin": 284,
    "sol_elmacik": 234, "sag_elmacik": 454, "sol_cene": 58, "sag_cene": 288,
    "sol_goz_dis": 33, "sag_goz_dis": 263, "burun_koprusu": 168,
}


def yuz_sekli_belirle(yuz_boyu, alin_genisligi, elmacik_genisligi, cene_genisligi):
    boy_en_orani = yuz_boyu / elmacik_genisligi
    alin_cene_orani = alin_genisligi / cene_genisligi
    elmacik_cene_farki = abs(elmacik_genisligi - cene_genisligi) / elmacik_genisligi
    if alin_cene_orani > 1.18:
        tip, oneri = "Kalp", "Yuvarlak veya Aviator modeller çene hattını dengeler."
    elif boy_en_orani < 1.25 and elmacik_cene_farki < 0.12:
        tip, oneri = "Kare", "Yuvarlak veya Oval çerçeveler keskin hatları yumuşatır."
    elif boy_en_orani < 1.25:
        tip, oneri = "Yuvarlak", "Kare veya Kedi Gözü çerçeveler yüzü daha ince gösterir."
    else:
        tip, oneri = "Oval", "Dengeli yüz hatlarına sahipsin; neredeyse tüm çerçeve modelleri yakışır."
    return tip, oneri, boy_en_orani, alin_cene_orani


def yuz_noktalarini_bul(goruntu_rgb):
    if hasattr(mp, "solutions"):
        with mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True) as ag:
            sonuc = ag.process(goruntu_rgb)
            return sonuc.multi_face_landmarks[0].landmark if sonuc.multi_face_landmarks else None
    model_yolu = Path(__file__).with_name("face_landmarker.task")
    if not model_yolu.exists():
        urlretrieve(MODEL_ADRESI, model_yolu)
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision as mp_vision
    secenekler = mp_vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_buffer=model_yolu.read_bytes()),
        running_mode=mp_vision.RunningMode.IMAGE,
        num_faces=1,
    )
    mp_goruntu = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(goruntu_rgb))
    with mp_vision.FaceLandmarker.create_from_options(secenekler) as isaretci:
        sonuc = isaretci.detect(mp_goruntu)
        return sonuc.face_landmarks[0] if sonuc.face_landmarks else None


def teknik_cizim_yap(goruntu_bgr, analiz):
    cizim = goruntu_bgr.copy()
    h, w = cizim.shape[:2]
    olcek = max(w, h) / 700.0
    kalinlik = max(1, int(round(2 * olcek)))
    yaricap = max(3, int(round(4 * olcek)))
    yazi_olcek = max(0.5, min(0.85, 0.65 * olcek))
    noktalar = analiz["noktalar"]
    hatlar = [
        ("sol_alin", "sag_alin", (255, 200, 0)),
        ("sol_elmacik", "sag_elmacik", (0, 255, 180)),
        ("sol_cene", "sag_cene", (255, 100, 180)),
        ("alin_ustu", "cene_ucu", (80, 180, 255)),
        ("sol_goz_dis", "sag_goz_dis", (0, 255, 255)),
    ]
    for bas, son, renk in hatlar:
        p1 = tuple(np.round(noktalar[bas]).astype(int))
        p2 = tuple(np.round(noktalar[son]).astype(int))
        cv2.line(cizim, p1, p2, renk, kalinlik, cv2.LINE_AA)
    for koordinat in noktalar.values():
        merkez = tuple(np.round(koordinat).astype(int))
        cv2.circle(cizim, merkez, yaricap + 1, (15, 23, 42), -1, cv2.LINE_AA)
        cv2.circle(cizim, merkez, yaricap, (248, 250, 252), -1, cv2.LINE_AA)
    metin = f"Goz Egim Acisi: {analiz['egim_acisi']:.1f} deg"
    yazi_kalinlik = max(1, int(round(1.6 * olcek)))
    (mw, mh), taban = cv2.getTextSize(metin, cv2.FONT_HERSHEY_SIMPLEX, yazi_olcek, yazi_kalinlik)
    ic_bosluk = max(8, int(round(10 * olcek)))
    x1, y1 = max(0, ic_bosluk), max(0, ic_bosluk)
    x2 = min(w, x1 + mw + ic_bosluk * 2)
    y2 = min(h, y1 + mh + taban + ic_bosluk * 2)
    if x2 > x1 and y2 > y1:
        bolge = cizim[y1:y2, x1:x2]
        dolgu = np.full_like(bolge, (15, 23, 42))
        cizim[y1:y2, x1:x2] = cv2.addWeighted(dolgu, 0.72, bolge, 0.28, 0)
        cv2.rectangle(cizim, (x1, y1), (x2 - 1, y2 - 1), (248, 189, 56), 1, cv2.LINE_AA)
        yazi_x = min(w - 1, x1 + ic_bosluk)
        yazi_y = min(h - 1, y1 + ic_bosluk + mh)
        cv2.putText(cizim, metin, (yazi_x, yazi_y), cv2.FONT_HERSHEY_SIMPLEX, yazi_olcek, (248, 250, 252), yazi_kalinlik, cv2.LINE_AA)
    return cizim


def yuz_analiz_et(goruntu_bgr, teknik_mod=False):
    h, w = goruntu_bgr.shape[:2]
    ham_noktalar = yuz_noktalarini_bul(cv2.cvtColor(goruntu_bgr, cv2.COLOR_BGR2RGB))
    if ham_noktalar is None:
        return None
    noktalar = {
        ad: np.array([ham_noktalar[idx].x * w, ham_noktalar[idx].y * h], dtype=np.float64)
        for ad, idx in KILIT_INDEKSLER.items()
    }
    yuz_boyu = float(np.linalg.norm(noktalar["cene_ucu"] - noktalar["alin_ustu"]))
    alin_genisligi = float(np.linalg.norm(noktalar["sag_alin"] - noktalar["sol_alin"]))
    elmacik_genisligi = float(np.linalg.norm(noktalar["sag_elmacik"] - noktalar["sol_elmacik"]))
    cene_genisligi = float(np.linalg.norm(noktalar["sag_cene"] - noktalar["sol_cene"]))
    goz_mesafesi = float(np.linalg.norm(noktalar["sag_goz_dis"] - noktalar["sol_goz_dis"]))
    if elmacik_genisligi <= 0 or cene_genisligi <= 0:
        return None
    sol_goz, sag_goz = noktalar["sol_goz_dis"], noktalar["sag_goz_dis"]
    egim_acisi = float(np.degrees(np.arctan2(sag_goz[1] - sol_goz[1], sag_goz[0] - sol_goz[0])))
    yuz_tipi, oneri, boy_en_orani, alin_cene_orani = yuz_sekli_belirle(
        yuz_boyu, alin_genisligi, elmacik_genisligi, cene_genisligi
    )
    sonuc = {
        "yuz_tipi": yuz_tipi,
        "oneri": oneri,
        "boy_en_orani": boy_en_orani,
        "alin_cene_orani": alin_cene_orani,
        "egim_acisi": egim_acisi,
        "noktalar": noktalar,
        "olcumler": {
            "yuz_boyu": yuz_boyu,
            "alin_genisligi": alin_genisligi,
            "elmacik_genisligi": elmacik_genisligi,
            "cene_genisligi": cene_genisligi,
            "goz_mesafesi": goz_mesafesi,
        },
    }
    if teknik_mod:
        sonuc["teknik_goruntu"] = teknik_cizim_yap(goruntu_bgr, sonuc)
    return sonuc
