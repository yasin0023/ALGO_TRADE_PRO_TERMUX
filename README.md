# ALGO_TRADE_PRO_TERMUX

Termux için MT5 Web Terminal demo motoru.

## Kurulum

Önce mevcut Termux ortamında `pymt5` kurulu olmalı ve şu değişkenler kabukta tanımlı olmalı:

- `PYMT5_SERVER`
- `PYMT5_LOGIN`
- `PYMT5_PASSWORD`

Şifreleri bu depoya, dosyalara veya ekran görüntülerine koymayın.

```bash
cd /root
source /root/mt5env/bin/activate
curl -fL https://raw.githubusercontent.com/yasin0023/ALGO_TRADE_PRO_TERMUX/main/termux_demo_bot.py -o termux_demo_bot.py
python termux_demo_bot.py
```

Bot yalnızca hesap yanıtı demo olduğunu doğrularsa ve işlem izni açıksa ilerler. Durum ve log dosyaları `termux_demo_state.json` ve `termux_demo_bot.log` olarak tutulur. Mevcut paper portföy dosyalarına dokunmaz.

**Önemli:** Bu depo herkese açıktır; yalnızca kod içerir. MT5 giriş bilgilerini buraya eklemeyin. İlk çalıştırmada broker sembol isimleri ve pymt5 sürüm API uyumu nedeniyle bazı semboller atlanabilir. Demo ortamında gözetimli kullanım içindir; gerçek hesapta kullanmayın.
