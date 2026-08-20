# box-with-lid

蓋付きのシンプルな箱 (CadQuery)。

- 箱: 上面が開いた四角い容器。`width` / `height` / `depth` は既定では**外寸**。
  `--size inner` を付けると**内寸 (中に入るものの寸法)** として扱う。
  このとき外寸は X/Y が `+2*thickness`、Z が `+thickness + lip_height` になり、
  指定したサイズの物が**蓋を閉じた状態でそのまま収まる** (蓋のリブの食い込み分を確保する)。
- 蓋: 天板 + 箱の内側に差し込むリブ (インロー) 。外形は箱と面一。
- はめあい: リブ本体は `clearance` 分だけ内壁から浮かせ、**突起 (既定は縦リブ) だけを当てる**。
  全周で接触させるとプリンタの寸法誤差がそのまま効いて硬くなりすぎるため、
  接触を数点に絞って `bump_interference` (片側の食い込み量) で締め代を調整する。
- 指かけタブ (オプション): `--tab true` で蓋の外側 (X+ 側) に張り出す板を 1 つ付ける。
  既定は無効。天板と面一 (印刷時は底面 Z=0 に接地) なのでサポート不要。
- 出力は既定で 1 ファイルに箱と蓋を `spacing` [mm] 離して並べた印刷姿勢 (どちらもサポート不要)。
  `--part box` / `--part lid` で片方だけを原点に置いて出力できる (ファイル名にも部品名が付く)。

## 使い方

```bash
make setup                                  # uv sync + pre-commit install
uv run box-with-lid build                   # dist/ に STL を出力
uv run box-with-lid build --depth 60 --width 40 --height 30
uv run box-with-lid build --size inner --depth 60 --width 40 --height 30  # 内寸で指定
uv run box-with-lid build --tab true        # 指かけタブ付き
uv run box-with-lid build --part lid        # 蓋だけ (--part box なら箱だけ)
uv run box-with-lid build --show            # ビューアで確認
uv run box-with-lid build out.stl           # 出力先を指定 (位置引数)
```

## 主なパラメータ

| オプション | 既定値 | 意味 |
|---|---|---|
| `--size` | `outer` | `--depth` 等の基準。`inner` は蓋を閉じた状態で収まる内寸 |
| `--depth` / `--width` / `--height` | 100 | 箱の X / Y / Z (蓋は含まない)。基準は `--size` 次第 |
| `--thickness` | 2.0 | 壁・底・天板の肉厚 |
| `--lip-height` | 6.0 | 蓋のリブ (差し込み部) の高さ |
| `--clearance` | 0.4 | 内リブ本体と内壁のすきま (片側)。ここは当てない |
| `--bump` | `rib` | 突起の形状。`rib` = 縦リブ (先端は球で導入付き) / `dot` = 球 (クリック感) / `none` = 突起なし |
| `--bump-size` | 1.5 | 突起の半径 |
| `--bump-interference` | 0.15 | 突起が内壁に食い込む量 (片側)。**硬ければ減らす / 緩ければ増やす** |
| `--bumps-per-side` | 2 | 1 辺あたりの突起の数 (4 辺すべてに付く) |
| `--tab` | `false` | 指かけタブを X+ 側に 1 つ付ける (`--tab true`) |
| `--tab-width` | 20.0 | タブの幅 (辺に沿う方向)。辺の長さに収まるようクランプされる |
| `--tab-extend` | 8.0 | タブの張り出し量。角は自動で丸める |
| `--tab-thickness` | (`thickness`) | タブの厚み。厚くすると箱の壁側に伸びてつまみやすくなる |
| `--part` | `both` | 出力する部品。`both` / `box` (箱だけ) / `lid` (蓋だけ) |
| `--spacing` | 10.0 | 両方出力するときに箱と蓋を並べる間隔 |
