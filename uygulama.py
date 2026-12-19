import io
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps
import streamlit as st
from moduller import gozluk_dosyalarini_bul, gozluk_yerlestir, teknik_cizim_yap, yuz_analiz_et

MODEL_ADLARI = {"yuvarlak": "Yuvarlak", "kare": "Kare", "kedi_gozu": "Kedi Gözü", "aviator": "Aviator"}


def stil_uygula():
    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.4rem; padding-bottom: 1.5rem; max-width: 1180px; }
        .baslik-alani { margin-bottom: 0.75rem; }
        .baslik-alani h1 { font-size: 1.85rem; margin-bottom: 0.2rem; }
        .baslik-alani p { color: #94A3B8; font-size: 0.95rem; margin: 0; }
        [data-testid="stMetric"] {
            background: linear-gradient(145deg, #131c31, #0f172a);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 14px;
            padding: 14px 18px;
        }
        [data-testid="stMetricLabel"] { color: #94A3B8; font-size: 0.85rem; }
        [data-testid="stMetricValue"] { color: #F8FAFC; font-size: 1.65rem; }
        .oneri-kutu {
            background: rgba(56, 189, 248, 0.1);
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-left: 4px solid #38BDF8;
            border-radius: 10px;
            padding: 11px 16px;
            margin: 0.5rem 0 1rem 0;
            color: #E2E8F0;
        }
        [data-testid="stImage"] img {
            max-height: 460px;
            width: auto !important;
            max-width: 100%;
            margin: 0 auto;
            display: block;
            object-fit: contain;
            border-radius: 10px;
        }
        .panel-baslik { font-size: 0.95rem; font-weight: 600; color: #CBD5E1; margin-bottom: 0.5rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def goruntu_hazirla(yuklenen_dosya):
    goruntu = ImageOps.exif_transpose(Image.open(yuklenen_dosya)).convert("RGB")
    genislik, yukseklik = goruntu.size
    en_uzun = max(genislik, yukseklik)
    if en_uzun > 1000:
        olcek = 1000.0 / en_uzun
        goruntu = goruntu.resize((max(1, int(round(genislik * olcek))), max(1, int(round(yukseklik * olcek)))), Image.Resampling.LANCZOS)
    return cv2.cvtColor(np.array(goruntu), cv2.COLOR_RGB2BGR)


def goruntuyu_png_yap(goruntu_bgr):
    tampon = io.BytesIO()
    Image.fromarray(cv2.cvtColor(goruntu_bgr, cv2.COLOR_BGR2RGB)).save(tampon, format="PNG")
    return tampon.getvalue()


def model_etiketi(dosya_yolu):
    return MODEL_ADLARI.get(dosya_yolu.stem, dosya_yolu.stem.replace("_", " ").title())


def ayarlari_sifirla():
    st.session_state["boyut_carpani"] = 1.15
    st.session_state["yatay_kaydirma"] = 0
    st.session_state["dikey_kaydirma"] = 0


st.set_page_config(page_title="Yüz Şekli Analizörü ve Sanal Gözlük", layout="wide")
stil_uygula()
st.markdown(
    "<div class='baslik-alani'><h1>Yüz Şekli Analizörü ve Sanal Gözlük Deneme</h1>"
    "<p>Portre fotoğrafı veya kameranızla yüz oranlarınızı analiz edin ve şeffaf gözlük modellerini anında deneyin.</p></div>",
    unsafe_allow_html=True,
)

gozluk_yollari = gozluk_dosyalarini_bul(Path(__file__).parent / "gozlukler")
secenek_haritasi = {"Gözlük Yok": None, **{model_etiketi(y): y for y in gozluk_yollari}}

st.sidebar.header("Kontrol Paneli")
giris_kaynagi = st.sidebar.radio("Giriş Kaynağı", ["Fotoğraf Yükle", "Kamerayla Çek"])
girdi = (
    st.sidebar.file_uploader("Portre Fotoğrafı Yükle", type=["jpg", "jpeg", "png", "webp"])
    if giris_kaynagi == "Fotoğraf Yükle"
    else None
)
st.session_state.setdefault("boyut_carpani", 1.15)
st.session_state.setdefault("yatay_kaydirma", 0)
st.session_state.setdefault("dikey_kaydirma", 0)

st.sidebar.divider()
secilen_etiket = st.sidebar.selectbox("Gözlük Modeli Seçimi", list(secenek_haritasi.keys()))
boyut_carpani = st.sidebar.slider("Gözlük Boyutu", 0.60, 1.80, step=0.05, key="boyut_carpani")
yatay_kaydirma = st.sidebar.slider("Yatay Konum (Sol / Sağ px)", -120, 120, step=1, key="yatay_kaydirma")
dikey_kaydirma = st.sidebar.slider("Dikey Konum (Yukarı / Aşağı px)", -100, 100, step=1, key="dikey_kaydirma")
st.sidebar.button("Konum ve Boyutu Sıfırla", on_click=ayarlari_sifirla, width="stretch")
teknik_mod = st.sidebar.checkbox("Teknik Görünüm (Ölçüm Çizgilerini Göster)", value=False)

if giris_kaynagi == "Kamerayla Çek":
    with st.columns([1, 2, 1])[1]:
        girdi = st.camera_input("Kamerayla Fotoğraf Çek")

if girdi is None:
    with st.container(border=True):
        st.info("Başlamak için sol panelden bir portre fotoğrafı (JPG, JPEG, PNG, WEBP) yükleyin veya kamerayla fotoğraf çekin.")
    st.stop()

orijinal_bgr = goruntu_hazirla(girdi)
analiz = yuz_analiz_et(orijinal_bgr, teknik_mod=False)
if analiz is None:
    st.warning("Fotoğrafta yüz tespit edilemedi. Lütfen yüzün net ve önden göründüğü bir fotoğraf deneyin.")
    with st.container(border=True):
        st.image(cv2.cvtColor(orijinal_bgr, cv2.COLOR_BGR2RGB), caption="Yüklenen Fotoğraf")
    st.stop()

k1, k2, k3 = st.columns(3)
k1.metric("Tespit Edilen Yüz Tipi", analiz["yuz_tipi"])
k2.metric("Yüz Boy/En Oranı", f"{analiz['boy_en_orani']:.2f}")
k3.metric("Göz Eğim Açısı (°)", f"{analiz['egim_acisi']:.1f}°")
st.markdown(f"<div class='oneri-kutu'><b>Çerçeve Önerisi:</b> {analiz['oneri']}</div>", unsafe_allow_html=True)

secilen_yol = secenek_haritasi[secilen_etiket]
sonuc_bgr = (
    gozluk_yerlestir(orijinal_bgr, secilen_yol, analiz["noktalar"], boyut_carpani, dikey_kaydirma, yatay_kaydirma)
    if secilen_yol is not None
    else orijinal_bgr.copy()
)
if teknik_mod:
    sonuc_bgr = teknik_cizim_yap(sonuc_bgr, analiz)

sol_sutun, sag_sutun = st.columns(2, gap="medium")
with sol_sutun:
    with st.container(border=True):
        st.markdown("<div class='panel-baslik'>Orijinal Fotoğraf</div>", unsafe_allow_html=True)
        st.image(cv2.cvtColor(orijinal_bgr, cv2.COLOR_BGR2RGB))
with sag_sutun:
    with st.container(border=True):
        st.markdown("<div class='panel-baslik'>Sanal Gözlük Sonucu</div>", unsafe_allow_html=True)
        st.image(cv2.cvtColor(sonuc_bgr, cv2.COLOR_BGR2RGB))

with st.columns([1, 1.2, 1])[1]:
    st.download_button(
        "Sonucu İndir (PNG)",
        data=goruntuyu_png_yap(sonuc_bgr),
        file_name="sanal_gozluk_sonucu.png",
        mime="image/png",
        type="primary",
        width="stretch",
    )
