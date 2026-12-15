# -*- coding: utf-8 -*-
"""
期末电影观影记录：数据清洗 + 总评分统计
数据文件：final_exam_movies.csv（9 列：record_id, movie_title, genre,
watch_channel, student_grade, duration_min, rating_10, cost_yuan, would_recommend）
"""

from pathlib import Path

import pandas as pd

CSV_PATH = r"C:\Users\Admin\Desktop\教师文件\final_exam_movies.csv"

# 让控制台打印 DataFrame 时，中文字符串按真实显示宽度对齐，列不会错位
pd.set_option("display.unicode.east_asian_width", True)

# 全部 9 个字段：去重时要求所有字段都相同才算重复记录
ALL_COLS = [
    "record_id", "movie_title", "genre", "watch_channel", "student_grade",
    "duration_min", "rating_10", "cost_yuan", "would_recommend",
]

# 关键列：缺一不可。
# record_id / movie_title 用来唯一标识一条观影记录；genre 用于后续分组；
# duration_min / rating_10 / cost_yuan 是后续数值校验与统计要用的指标
KEY_COLS = ["record_id", "movie_title", "genre", "duration_min", "rating_10", "cost_yuan"]

# 各数值列的合理上限（超过视为录入错误/异常值）：
#   片长 > 600 分钟（10 小时）、评分 > 10 分（满分制）、花费 > 500 元
MAX_DURATION = 600
MAX_RATING = 10
MAX_COST = 500


def report(step_name: str, before: int, after: int) -> None:
    """统一打印每一步清洗的结果：删除了几条、还剩多少行"""
    print(f"[{step_name}] 删除 {before - after} 条，剩余 {after} 行")


# ============================================================
# 1. 读取数据
# ============================================================
# encoding="utf-8-sig"：去掉文件开头的 BOM 字符，避免中文乱码/列名异常
df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")

print("=" * 60)
print("1. 原始数据概况")
print("=" * 60)
print(f"原始行数: {len(df)}，列数: {df.shape[1]}")
print("\n各列缺失值数量:")
print(df.isna().sum())

# ============================================================
# 2. 数据清洗（每一步都打印删除条数与剩余行数）
# ============================================================
print("\n" + "=" * 60)
print("2. 数据清洗过程")
print("=" * 60)

# 2.1 去重：9 个字段完全一致的记录视为重复，只保留第一条
before = len(df)
df = df.drop_duplicates(subset=ALL_COLS).reset_index(drop=True)
report("2.1 按全部字段去重", before, len(df))

# 2.2 删除关键列空值：关键列任一为空，该记录无法参与后续统计，整行删除
before = len(df)
df = df.dropna(subset=KEY_COLS).reset_index(drop=True)
report("2.2 删除关键列空值", before, len(df))

# 2.3 剔除负数值：片长、评分、花费都不应小于 0
#     注意：cost_yuan == 0 是合法值（如校园露天放映免费场次），不能用 <= 0 误删
before = len(df)
negative_mask = (
    (df["duration_min"] < 0)
    | (df["rating_10"] < 0)
    | (df["cost_yuan"] < 0)
)
df = df.loc[~negative_mask].reset_index(drop=True)
report("2.3 剔除负数值", before, len(df))

# 2.4 剔除过高的不合理值：超出合理上限的视为录入错误
before = len(df)
too_high_mask = (
    (df["duration_min"] > MAX_DURATION)   # 片长超过 600 分钟
    | (df["rating_10"] > MAX_RATING)      # 评分超过 10 分
    | (df["cost_yuan"] > MAX_COST)        # 单次花费超过 500 元
)
df = df.loc[~too_high_mask].reset_index(drop=True)
report("2.4 剔除过高的值", before, len(df))

print(f"\n清洗完成，最终有效数据 {len(df)} 行。")

# 2.5 导出清洗后的副本：保存在源文件同目录，文件名加 _cleaned 后缀，
#     用 utf-8-sig 编码写回，Excel 直接双击打开也不会中文乱码；index=False 不写行号列
output_path = Path(CSV_PATH).with_name("final_exam_movies_cleaned.csv")
df.to_csv(output_path, index=False, encoding="utf-8-sig")
print(f"清洗后的副本已保存至: {output_path}")

# ============================================================
# 3. 各电影总评分 + 均值/中位数 + 分组排行榜
# ============================================================
print("\n" + "=" * 60)
print("3. 各电影总评分统计")
print("=" * 60)

# 3.1 计算每部电影的总评分：
#     同一部电影可能对应多条观影记录（不同学生观看），
#     按 movie_title + genre 分组后，把 rating_10 求和即为总评分，
#     同时算出平均分和记录条数方便对照
movie_scores = (
    df.groupby(["movie_title", "genre"], as_index=False)
      .agg(
          total_rating=("rating_10", "sum"),    # 总评分
          avg_rating=("rating_10", "mean"),     # 平均评分
          record_count=("rating_10", "count"),  # 参与统计的记录条数
      )
)

# 3.2 总评分的均值与中位数
print(f"各电影总评分的均值  : {movie_scores['total_rating'].mean():.2f}")
print(f"各电影总评分的中位数: {movie_scores['total_rating'].median():.2f}")

# 3.3 各电影总评分排行榜（从高到低），控制台只展示前 10 名
movie_rank = movie_scores.sort_values("total_rating", ascending=False).reset_index(drop=True)
movie_rank.index = movie_rank.index + 1          # 名次从 1 开始
movie_rank.index.name = "排名"
print("\n各电影总评分排行榜（Top 10）:")
print(movie_rank.head(10))

# 3.4 分组排行榜：按题材 / 观看渠道 / 年级 三个维度，各自汇总后从高到低排名
for group_col, label in [("genre", "题材"), ("watch_channel", "观看渠道"), ("student_grade", "年级")]:
    group_rank = (
        df.groupby(group_col)
          .agg(
              total_rating=("rating_10", "sum"),      # 该组总评分
              avg_rating=("rating_10", "mean"),       # 该组平均评分
              movie_count=("movie_title", "nunique"), # 该组影片数
              record_count=("record_id", "count"),    # 该组记录条数
          )
          .sort_values("total_rating", ascending=False)
    )
    group_rank.index.name = label
    print(f"\n按{label}分组排行榜（按总评分降序）:")
    print(group_rank)
