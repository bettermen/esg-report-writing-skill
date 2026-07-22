#!/usr/bin/env python3
"""生成ESG重要性议题矩阵图与议题排序表。

输入CSV（逗号分隔，含表头）：
  议题,财务重要性,影响重要性
  应对气候变化,4.5,4.8
  ...（评分1-5）

用法：
  python3 materiality_matrix.py input.csv -o matrix.png --table ranking.csv
"""
import argparse
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd

# 中文字体回退（脚本独立运行时也能正常显示中文）
import glob as _glob

for _path in _glob.glob("/usr/share/fonts/**/*CJK*", recursive=True) + \
             _glob.glob("/usr/share/fonts/**/*HanSans*", recursive=True) + \
             _glob.glob("/usr/share/fonts/**/*wqy*", recursive=True):
    try:
        font_manager.fontManager.addfont(_path)
    except Exception:
        pass
_cjk = {f.name for f in font_manager.fontManager.ttflist}
for _name in ("Noto Sans CJK SC", "Noto Sans SC", "WenQuanYi Zen Hei",
              "Source Han Sans SC", "Microsoft YaHei", "SimHei"):
    if _name in _cjk:
        plt.rcParams["font.family"] = [_name]
        break
plt.rcParams["axes.unicode_minus"] = False


def load(path):
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    required = {"议题", "财务重要性", "影响重要性"}
    if not required.issubset(df.columns):
        sys.exit(f"CSV必须包含列：{required}，当前列为：{list(df.columns)}")
    for col in ("财务重要性", "影响重要性"):
        df[col] = pd.to_numeric(df[col], errors="raise")
        if not df[col].between(1, 5).all():
            sys.exit(f"{col} 评分须在1-5之间")
    return df


def classify(row, t=3.0):
    hi_f, hi_i = row["财务重要性"] >= t, row["影响重要性"] >= t
    if hi_f and hi_i:
        return "双重重要（四要素完整披露）"
    if hi_f:
        return "财务重要（参照四要素披露）"
    if hi_i:
        return "影响重要（按议题指标披露）"
    return "一般（简要披露）"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--output", default="materiality_matrix.png")
    ap.add_argument("--table", default="topic_ranking.csv")
    ap.add_argument("--threshold", type=float, default=3.0)
    args = ap.parse_args()

    df = load(args.csv)
    df["类别"] = df.apply(lambda r: classify(r, args.threshold), axis=1)
    df["综合得分"] = (df["财务重要性"] + df["影响重要性"]) / 2
    df = df.sort_values("综合得分", ascending=False).reset_index(drop=True)
    df.insert(0, "排名", df.index + 1)
    df.to_csv(args.table, index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(10, 8))
    colors = {"双重重要（四要素完整披露）": "#c0392b",
              "财务重要（参照四要素披露）": "#e67e22",
              "影响重要（按议题指标披露）": "#2980b9",
              "一般（简要披露）": "#95a5a6"}
    for cat, color in colors.items():
        sub = df[df["类别"] == cat]
        ax.scatter(sub["影响重要性"], sub["财务重要性"], s=90, c=color, label=cat, zorder=3)
    for _, r in df.iterrows():
        ax.annotate(r["议题"], (r["影响重要性"], r["财务重要性"]),
                    textcoords="offset points", xytext=(8, 5), fontsize=9)
    t = args.threshold
    ax.axvline(t, color="#7f8c8d", ls="--", lw=1)
    ax.axhline(t, color="#7f8c8d", ls="--", lw=1)
    ax.set_xlim(1, 5.3)
    ax.set_ylim(1, 5.3)
    ax.set_xlabel("影响重要性（对经济、社会和环境的影响）")
    ax.set_ylabel("财务重要性（对企业价值的影响）")
    ax.set_title("ESG 重要性议题矩阵（双重重要性）")
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.output, dpi=150)
    print(f"矩阵图：{args.output}\n排序表：{args.table}")
    print(df[["排名", "议题", "财务重要性", "影响重要性", "类别"]].to_string(index=False))


if __name__ == "__main__":
    main()
