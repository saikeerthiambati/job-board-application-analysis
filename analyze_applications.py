"""Job-board application analysis.
Run: python analyze_applications.py job-board-applications.csv
Requires: pandas, matplotlib
Writes summary CSV files and q3_reply_gap_chart.png to ./analysis_output/.
"""
import sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("job-board-applications.csv")
out = Path("analysis_output")
out.mkdir(exist_ok=True)

raw = pd.read_csv(input_path)
df = raw.drop_duplicates(subset="application_id", keep="first").copy()
df["stipend_inr_month"] = pd.to_numeric(df["stipend_inr_month"], errors="coerce")
df["days_to_first_reply"] = pd.to_numeric(df["days_to_first_reply"], errors="coerce")
df["steps_done"] = pd.to_numeric(df["steps_done"], errors="coerce")
df["paid_type"] = df["stipend_inr_month"].gt(0).map({True: "Paid", False: "Unpaid"})
df["source_clean"] = df["source"].fillna("Unknown")

# Q1: hires per 100 applications by source.
source_summary = (
    df.groupby("source_clean")
      .agg(applications=("application_id", "nunique"),
           hires=("hired", lambda s: s.eq("yes").sum()))
      .reset_index()
)
source_summary["hires_per_100_applications"] = 100 * source_summary["hires"] / source_summary["applications"]
source_summary = source_summary.sort_values("hires_per_100_applications", ascending=False)
source_summary.to_csv(out / "q1_hires_by_source.csv", index=False)

role_source = (
    df.pivot_table(index="role_category", columns="source_clean", values="hired",
                   aggfunc=lambda s: 100 * s.eq("yes").sum() / len(s))
      .reset_index()
)
role_source.to_csv(out / "q1_hire_rate_by_role_and_source.csv", index=False)
role_source_counts = (
    df.pivot_table(index="role_category", columns="source_clean", values="application_id",
                   aggfunc="nunique", fill_value=0)
      .reset_index()
)
role_source_counts.to_csv(out / "q1_application_counts_by_role_and_source.csv", index=False)

# Q2: all four steps versus fewer than four.
df["completed_all_4"] = df["steps_done"].eq(4)
steps_summary = (
    df.groupby("completed_all_4")
      .agg(applications=("application_id", "nunique"),
           shortlisted=("shortlisted", lambda s: s.eq("yes").sum()))
      .reset_index()
)
steps_summary["shortlist_rate_pct"] = 100 * steps_summary["shortlisted"] / steps_summary["applications"]
steps_summary.to_csv(out / "q2_shortlist_by_steps.csv", index=False)

# Q3: response-time statistics among recorded replies; missing reply days = no reply recorded.
reply_summary = (
    df.groupby("paid_type")
      .agg(applications=("application_id", "nunique"),
           replies_recorded=("days_to_first_reply", "count"),
           never_replied=("days_to_first_reply", lambda s: s.isna().sum()),
           mean_days_to_reply=("days_to_first_reply", "mean"),
           median_days_to_reply=("days_to_first_reply", "median"))
      .reset_index()
)
reply_summary["never_replied_pct"] = 100 * reply_summary["never_replied"] / reply_summary["applications"]
reply_summary.to_csv(out / "q3_reply_by_paid_type.csv", index=False)

role_reply = (
    df.groupby(["role_category", "paid_type"])
      .agg(applications=("application_id", "nunique"),
           never_replied=("days_to_first_reply", lambda s: s.isna().sum()),
           median_days_to_reply=("days_to_first_reply", "median"))
      .reset_index()
)
role_reply["never_replied_pct"] = 100 * role_reply["never_replied"] / role_reply["applications"]
role_reply.to_csv(out / "q3_reply_by_role_and_paid_type.csv", index=False)

# One chart answering Q3: paid vs unpaid reply speed and non-response rate.
plot_data = reply_summary.set_index("paid_type").reindex(["Paid", "Unpaid"])
fig, axes = plt.subplots(1, 2, figsize=(10, 4.8))
labels = ["Paid", "Unpaid"]
medians = plot_data["median_days_to_reply"].tolist()
no_reply = plot_data["never_replied_pct"].tolist()

bars1 = axes[0].bar(labels, medians)
axes[0].set_title("Median time to first reply")
axes[0].set_ylabel("Days (recorded replies only)")
axes[0].bar_label(bars1, fmt="%.1f days", padding=3)
axes[0].set_ylim(0, max(medians) * 1.25)

bars2 = axes[1].bar(labels, no_reply)
axes[1].set_title("Applications with no recorded reply")
axes[1].set_ylabel("Percent of applications")
axes[1].bar_label(bars2, fmt="%.1f%%", padding=3)
axes[1].set_ylim(0, max(no_reply) * 1.25)

fig.suptitle("Paid vs unpaid roles: reply experience", fontsize=13)
fig.text(0.5, 0.01, "Reply-time median excludes applications with no recorded reply.", ha="center", fontsize=8)
fig.tight_layout(rect=[0, 0.05, 1, 0.93])
fig.savefig(out / "q3_reply_gap_chart.png", dpi=180, bbox_inches="tight")
plt.close(fig)

# Data-quality diagnostics: flag outcomes recorded despite 0-1 completed steps,
# and report raw work_mode spelling/case variants.
low_steps = df["steps_done"].le(1)
low_steps_positive_outcome = low_steps & (df["shortlisted"].eq("yes") | df["hired"].eq("yes"))
raw_work_modes = df["work_mode"].fillna("<missing>").astype(str).value_counts(dropna=False)
quality_rows = [
    {"check": "rows_in_original_file", "value": len(raw)},
    {"check": "unique_applications_after_deduplication", "value": df["application_id"].nunique()},
    {"check": "duplicate_rows_removed", "value": len(raw) - len(df)},
    {"check": "missing_source", "value": df["source"].isna().sum()},
    {"check": "missing_reply_days_treated_as_no_reply_recorded", "value": df["days_to_first_reply"].isna().sum()},
    {"check": "shortlisted_or_hired_with_0_or_1_steps", "value": int(low_steps_positive_outcome.sum())},
    {"check": "hired_with_0_or_1_steps", "value": int((low_steps & df["hired"].eq("yes")).sum())},
    {"check": "distinct_raw_work_mode_labels", "value": int(df["work_mode"].nunique(dropna=True))},
]
for label, count in raw_work_modes.items():
    quality_rows.append({"check": f"work_mode_label__{label}", "value": int(count)})
pd.DataFrame(quality_rows).to_csv(out / "data_quality_checks.csv", index=False)

print(f"Analysis complete. Results and chart saved to: {out.resolve()}")
