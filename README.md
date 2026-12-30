# Tamsui Senrin Fireworks / 淡水千輪煙火

![preview](preview.png)

New Year's Eve in Tamsui

淡水跨年

15 seconds, 1920×1080, silent. / 15 秒，1920×1080，無聲。

## How to run / 怎麼跑

1. Download the ZIP
2. Unzip it
3. Double-click `run.bat`

1. 下載 ZIP
2. 解壓縮
3. 雙擊 `run.bat`

Wait a bit and the video opens by itself. It's saved in the `out` folder.
The first run downloads what it needs, so you need internet. After that
it's fast.

等一下，影片會自己打開，檔案在 `out` 資料夾裡。
第一次跑會下載需要的東西，要有網路，之後就快了。

## Run it manually / 手動跑

If you prefer the terminal: / 想自己打指令的話：

```powershell
winget install --id=astral-sh.uv -e
uv venv --python 3.12
uv pip install -r requirements.txt
uv run render.py tamsui
```

The video lands at `out\formflux_tamsui.mp4`.
影片會出現在 `out\formflux_tamsui.mp4`。

## Tweak it / 改改看

Want more blooms, different colors, a bigger willow in the middle?
Change the numbers in `episodes/tamsui.py` and run it again.
That's how I did it — change a number, look at the picture.

想多一點花、換顏色、中央垂柳大一點，改 `episodes/tamsui.py`
裡的數字再跑一次就好。我也是這樣邊改邊看的。


