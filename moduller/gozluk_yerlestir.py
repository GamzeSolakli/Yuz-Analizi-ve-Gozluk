from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def gozluk_kaydet(dosya_yolu, bgra):
    Image.fromarray(cv2.cvtColor(bgra, cv2.COLOR_BGRA2RGBA), mode="RGBA").save(dosya_yolu, format="PNG")


def parlama_ekle(tuval, mx, my):
    cv2.line(tuval, (mx - 34, my - 24), (mx - 10, my - 42), (255, 255, 255, 95), 4, cv2.LINE_AA)
    cv2.line(tuval, (mx - 20, my - 14), (mx - 4, my - 26), (255, 255, 255, 65), 2, cv2.LINE_AA)


def cokgen_gozluk_ciz(sol_pts, sag_pts, cerceve, cam, kalinlik, kopru_y, sap_y, ust_bar=False):
    tuval = np.zeros((220, 600, 4), dtype=np.uint8)
    for pts in (sol_pts, sag_pts):
        cokgen = np.array(pts, dtype=np.int32)
        cv2.fillPoly(tuval, [cokgen], cam, cv2.LINE_AA)
        cv2.polylines(tuval, [cokgen], True, cerceve, kalinlik, cv2.LINE_AA)
        parlama_ekle(tuval, int(np.mean(cokgen[:, 0])), int(np.mean(cokgen[:, 1])))
    cv2.ellipse(tuval, (300, kopru_y), (35, 14), 0, 195, 345, cerceve, max(4, kalinlik - 2), cv2.LINE_AA)
    if ust_bar:
        cv2.line(tuval, (254, 58), (346, 58), cerceve, max(4, kalinlik - 1), cv2.LINE_AA)
    cv2.line(tuval, (48, sap_y), (sol_pts[0][0], sol_pts[0][1]), cerceve, kalinlik, cv2.LINE_AA)
    cv2.line(tuval, (sag_pts[0][0], sag_pts[0][1]), (552, sap_y), cerceve, kalinlik, cv2.LINE_AA)
    return tuval


def yuvarlak_gozluk_ciz():
    tuval = np.zeros((220, 600, 4), dtype=np.uint8)
    cerceve, cam = (65, 165, 215, 255), (210, 175, 120, 95)
    for mx in (185, 415):
        cv2.circle(tuval, (mx, 110), 76, cam, -1, cv2.LINE_AA)
        cv2.circle(tuval, (mx, 110), 76, cerceve, 8, cv2.LINE_AA)
        parlama_ekle(tuval, mx, 110)
    cv2.ellipse(tuval, (300, 98), (39, 18), 0, 195, 345, cerceve, 7, cv2.LINE_AA)
    cv2.line(tuval, (48, 102), (109, 104), cerceve, 7, cv2.LINE_AA)
    cv2.line(tuval, (491, 104), (552, 102), cerceve, 7, cv2.LINE_AA)
    return tuval


def ornek_gozlukleri_olustur(klasor_yolu):
    klasor = Path(klasor_yolu)
    klasor.mkdir(parents=True, exist_ok=True)
    modeller = {
        "yuvarlak.png": yuvarlak_gozluk_ciz,
        "kare.png": lambda: cokgen_gozluk_ciz(
            [[92, 56], [268, 56], [260, 166], [100, 166]],
            [[508, 56], [332, 56], [340, 166], [500, 166]],
            (45, 42, 40, 255), (120, 105, 95, 115), 13, 84, 68,
        ),
        "kedi_gozu.png": lambda: cokgen_gozluk_ciz(
            [[76, 46], [268, 76], [254, 158], [150, 168], [94, 124]],
            [[524, 46], [332, 76], [346, 158], [450, 168], [506, 124]],
            (55, 25, 115, 255), (145, 110, 165, 105), 11, 88, 54,
        ),
        "aviator.png": lambda: cokgen_gozluk_ciz(
            [[92, 62], [266, 62], [268, 128], [216, 178], [134, 174], [90, 122]],
            [[508, 62], [334, 62], [332, 128], [384, 178], [466, 174], [510, 122]],
            (185, 190, 195, 255), (55, 90, 50, 140), 6, 92, 74, True,
        ),
    }
    for dosya_adi, cizici in modeller.items():
        hedef = klasor / dosya_adi
        if not hedef.exists():
            gozluk_kaydet(hedef, cizici())


def gozluk_dosyalarini_bul(klasor_yolu):
    klasor = Path(klasor_yolu)
    ornek_gozlukleri_olustur(klasor)
    return sorted(klasor.glob("*.png"))


def gozluk_yukle(dosya_yolu):
    bgra = cv2.cvtColor(np.array(Image.open(dosya_yolu).convert("RGBA")), cv2.COLOR_RGBA2BGRA)
    ys, xs = np.where(bgra[:, :, 3] > 10)
    if len(xs) > 0 and len(ys) > 0:
        bgra = bgra[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return bgra


def gozluk_egim_acisi(sol_goz, sag_goz):
    return float(np.degrees(np.arctan2(sag_goz[1] - sol_goz[1], sag_goz[0] - sol_goz[0])))


def gozluk_dondur(gozluk_bgra, aci):
    h, w = gozluk_bgra.shape[:2]
    merkez = (w / 2.0, h / 2.0)
    matris = cv2.getRotationMatrix2D(merkez, -aci, 1.0)
    cos_a, sin_a = abs(matris[0, 0]), abs(matris[0, 1])
    yeni_w, yeni_h = max(1, int(np.ceil(h * sin_a + w * cos_a))), max(1, int(np.ceil(h * cos_a + w * sin_a)))
    matris[0, 2] += (yeni_w / 2.0) - merkez[0]
    matris[1, 2] += (yeni_h / 2.0) - merkez[1]
    return cv2.warpAffine(gozluk_bgra, matris, (yeni_w, yeni_h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def gozluk_yerlestir(goruntu_bgr, gozluk_yolu, noktalar, boyut_carpani=1.15, dikey_kaydirma=0, yatay_kaydirma=0):
    sonuc = goruntu_bgr.copy()
    gozluk = gozluk_yukle(gozluk_yolu)
    sol_goz, sag_goz, burun = noktalar["sol_goz_dis"], noktalar["sag_goz_dis"], noktalar["burun_koprusu"]
    goz_mesafesi = float(np.linalg.norm(sag_goz - sol_goz))
    if goz_mesafesi <= 1.0:
        return sonuc
    hedef_w = max(1, int(round(goz_mesafesi * 1.12 * boyut_carpani)))
    hedef_h = max(1, int(round(gozluk.shape[0] * (hedef_w / gozluk.shape[1]))))
    interpolasyon = cv2.INTER_AREA if hedef_w < gozluk.shape[1] else cv2.INTER_LINEAR
    olcekli = cv2.resize(gozluk, (hedef_w, hedef_h), interpolation=interpolasyon)
    dondurulmus = gozluk_dondur(olcekli, gozluk_egim_acisi(sol_goz, sag_goz))
    gh, gw = dondurulmus.shape[:2]
    fh, fw = sonuc.shape[:2]
    x1 = int(round(burun[0] + yatay_kaydirma)) - gw // 2
    y1 = int(round(burun[1] + dikey_kaydirma)) - gh // 2
    kirp_x1, kirp_y1, kirp_x2, kirp_y2 = max(0, x1), max(0, y1), min(fw, x1 + gw), min(fh, y1 + gh)
    if kirp_x1 >= kirp_x2 or kirp_y1 >= kirp_y2:
        return sonuc
    gx1, gy1 = kirp_x1 - x1, kirp_y1 - y1
    parca = dondurulmus[gy1:gy1 + (kirp_y2 - kirp_y1), gx1:gx1 + (kirp_x2 - kirp_x1)]
    alfa = parca[:, :, 3:4].astype(np.float32) / 255.0
    arka = sonuc[kirp_y1:kirp_y2, kirp_x1:kirp_x2].astype(np.float32)
    on = parca[:, :, :3].astype(np.float32)
    sonuc[kirp_y1:kirp_y2, kirp_x1:kirp_x2] = np.clip(on * alfa + arka * (1.0 - alfa), 0, 255).astype(np.uint8)
    return sonuc
