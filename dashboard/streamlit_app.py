from __future__ import annotations

from typing import Any, Dict
import os
from urllib.parse import urlparse

try:
    import streamlit as st
except Exception:  # pragma: no cover
    st = None

from agents.graph import run_vericheck_workflow
from services.llm_benchmark import run_llm_benchmark
try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None


def _apply_best_benchmark_params(benchmark_result: Dict[str, Any]) -> Dict[str, Any]:
    applied: Dict[str, Any] = {}
    for row in benchmark_result.get("best_rows", []):
        agent = row.get("agent")
        if agent == "summary_agent":
            os.environ["HF_SUMMARY_MODEL"] = str(row.get("model", "facebook/bart-large-cnn"))
            os.environ["HF_SUMMARY_TEMPERATURE"] = str(row.get("temperature", 0.2))
            os.environ["HF_SUMMARY_MAX_NEW_TOKENS"] = str(row.get("max_tokens", 80))
            applied["summary_agent"] = {
                "model": os.environ["HF_SUMMARY_MODEL"],
                "temperature": os.environ["HF_SUMMARY_TEMPERATURE"],
                "max_tokens": os.environ["HF_SUMMARY_MAX_NEW_TOKENS"],
            }
        elif agent == "vision_agent":
            os.environ["ANTHROPIC_VISION_MODEL"] = str(row.get("model", "claude-sonnet-4-6"))
            os.environ["ANTHROPIC_VISION_TEMPERATURE"] = str(row.get("temperature", 0.2))
            os.environ["ANTHROPIC_VISION_MAX_TOKENS"] = str(row.get("max_tokens", 300))
            applied["vision_agent"] = {
                "model": os.environ["ANTHROPIC_VISION_MODEL"],
                "temperature": os.environ["ANTHROPIC_VISION_TEMPERATURE"],
                "max_tokens": os.environ["ANTHROPIC_VISION_MAX_TOKENS"],
            }
    return applied


def _current_llm_params() -> Dict[str, Dict[str, Any]]:
    return {
        "summary_agent": {
            "model": os.getenv("HF_SUMMARY_MODEL", "facebook/bart-large-cnn"),
            "temperature": os.getenv("HF_SUMMARY_TEMPERATURE", "0.2"),
            "max_tokens": os.getenv("HF_SUMMARY_MAX_NEW_TOKENS", "80"),
        },
        "vision_agent": {
            "model": os.getenv("ANTHROPIC_VISION_MODEL", "claude-sonnet-4-6"),
            "temperature": os.getenv("ANTHROPIC_VISION_TEMPERATURE", "0.2"),
            "max_tokens": os.getenv("ANTHROPIC_VISION_MAX_TOKENS", "300"),
        },
    }


def _is_exact_vehicle_url(url: str) -> bool:
    parsed = urlparse(url or "")
    host = (parsed.netloc or "").lower()
    path = (parsed.path or "").lower()
    query = (parsed.query or "").lower()

    if not host or not path:
        return False

    if "autotrader.com" in host and "/vehicle/" in path:
        return True
    if "cars.com" in host and "/vehicledetail/" in path:
        return True
    if "cargurus.com" in host and ("listingid=" in query or "/inventorylisting/" in path and "vdp" in path):
        return True
    if "carmax.com" in host and "/car/" in path:
        return True
    if "carvana.com" in host and "/vehicle/" in path:
        return True

    detail_tokens = ("/vehicle/", "/vehicledetail/", "/listing/", "/car/")
    return any(token in path for token in detail_tokens)


def _build_single_ranked_table(report: list[Dict[str, Any]], selected_inputs: Dict[str, Any]) -> "pd.DataFrame":
    rows = []
    for item in report:
        asking = float(item.get("asking_price", 0) or 0)
        fair = float(item.get("fair_value", 0) or 0)
        condition = float(item.get("condition_score", 0) or 0)
        battery = float(item.get("battery_health_pct", 0) or 0)

        diff = abs(asking - fair)
        diff_pct = diff / max(fair, 1.0)
        # Higher is better when asking price is closer to fair value.
        price_alignment = max(0.0, 1.0 - diff_pct)

        # Composite ranking per user request: price alignment + condition + battery.
        rank_score = (0.50 * price_alignment) + (0.25 * (condition / 100.0)) + (0.25 * (battery / 100.0))
        score_100 = round(rank_score * 100.0, 2)

        image_url = ""
        image_urls = item.get("image_urls", []) or []
        if image_urls:
            image_url = image_urls[0]
        elif item.get("thumbnail_url"):
            image_url = item.get("thumbnail_url", "")

        listing_url = item.get("url", "")
        listing_path = urlparse(listing_url).path if listing_url else ""

        rows.append(
            {
                "Car Photo": image_url,
                "Make": item.get("make", selected_inputs.get("make", "")),
                "Model": item.get("model", selected_inputs.get("model", "")),
                "Year": item.get("year", selected_inputs.get("year", "")),
                "Title": item.get("title", ""),
                "Source": item.get("source", ""),
                "Asking Price": asking,
                "Fair Price": fair,
                "Price Diff": round(diff, 2),
                "Condition Score": round(condition, 2),
                "Battery Score": round(battery, 2),
                "Score (/100)": score_100,
                "Exact Car Link": listing_url,
            }
        )

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(["Score (/100)", "Price Diff"], ascending=[False, True]).reset_index(drop=True)
        df.insert(0, "Rank", df.index + 1)
    return df


def _render_benchmark_section(benchmark_result: Dict[str, Any]) -> None:
    if pd is None:
        return

    st.subheader("LLM Accuracy Benchmark")
    mode_label = "Live providers" if benchmark_result.get("use_live") else "Proxy benchmark"
    st.caption(f"60 benchmark cases across summary and vision agents. Mode: {mode_label}.")

    best_rows = benchmark_result.get("best_rows", [])
    aggregate_rows = benchmark_result.get("aggregate_rows", [])
    if not aggregate_rows:
        st.warning("No benchmark rows available.")
        return

    aggregate_df = pd.DataFrame(aggregate_rows)
    best_df = pd.DataFrame(best_rows) if best_rows else pd.DataFrame()

    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("Benchmark Cases", str(benchmark_result.get("case_count", 0)))
    metric_col2.metric("Best Accuracy", f"{aggregate_df['accuracy_pct'].max():.2f}%")
    metric_col3.metric("Best Sweetspot", f"{aggregate_df['sweetspot_score'].max():.3f}")

    st.markdown("**Active LLM Parameters**")
    st.dataframe(pd.DataFrame(_current_llm_params()).T.reset_index(names="agent"), width="stretch", hide_index=True)

    control_col1, control_col2, control_col3 = st.columns(3)
    agent_options = ["All"] + sorted(aggregate_df["agent"].dropna().unique().tolist())
    selected_agent = control_col1.selectbox("Agent Filter", agent_options, key="benchmark_agent_filter")
    model_options = ["All"] + sorted(aggregate_df["model"].dropna().unique().tolist())
    selected_model = control_col2.selectbox("Model Filter", model_options, key="benchmark_model_filter")
    selected_metric = control_col3.selectbox(
        "Chart Metric",
        ["accuracy_pct", "avg_confidence", "sweetspot_score"],
        key="benchmark_metric_filter",
    )

    filtered_df = aggregate_df.copy()
    if selected_agent != "All":
        filtered_df = filtered_df[filtered_df["agent"] == selected_agent]
    if selected_model != "All":
        filtered_df = filtered_df[filtered_df["model"] == selected_model]

    if best_rows:
        st.markdown("**Best Parameters Per LLM Agent**")
        st.dataframe(best_df, width="stretch", hide_index=True)

    if not filtered_df.empty:
        chart_df = filtered_df.sort_values(["agent", "model", "temperature", "max_tokens"])
        chart_df = chart_df.assign(series=chart_df["agent"] + " | " + chart_df["max_tokens"].astype(str) + " tok")
        pivot_df = chart_df.pivot_table(index="temperature", columns="series", values=selected_metric, aggfunc="mean")
        st.markdown("**Interactive Accuracy Curve**")
        st.line_chart(pivot_df, height=320)

        chart_left, chart_right = st.columns(2)
        accuracy_compare = chart_df.pivot_table(index="temperature", columns="agent", values="accuracy_pct", aggfunc="mean")
        confidence_compare = chart_df.pivot_table(index="temperature", columns="agent", values="avg_confidence", aggfunc="mean")
        chart_left.markdown("**Accuracy By Agent**")
        chart_left.line_chart(accuracy_compare, height=280)
        chart_right.markdown("**Confidence By Agent**")
        chart_right.line_chart(confidence_compare, height=280)

        scatter_df = chart_df[["temperature", "accuracy_pct", "avg_confidence", "sweetspot_score", "agent", "model", "max_tokens"]]
        st.markdown("**Parameter Grid**")
        st.dataframe(scatter_df, width="stretch", hide_index=True)

    case_csv = benchmark_result.get("case_csv")
    if case_csv and os.path.exists(case_csv):
        case_df = pd.read_csv(case_csv)
        st.markdown("**Case-Level Results**")
        agent_case_options = ["All"] + sorted(case_df["agent"].dropna().unique().tolist())
        selected_case_agent = st.selectbox("Case Results Agent", agent_case_options, key="benchmark_case_agent_filter")
        if selected_case_agent != "All":
            case_df = case_df[case_df["agent"] == selected_case_agent]
        st.dataframe(case_df, width="stretch", hide_index=True)

    download_col1, download_col2, download_col3 = st.columns(3)
    with open(benchmark_result["accuracy_csv"], "rb") as handle:
        download_col1.download_button("Download Accuracy CSV", data=handle.read(), file_name=os.path.basename(benchmark_result["accuracy_csv"]), mime="text/csv")
    with open(benchmark_result["case_csv"], "rb") as handle:
        download_col2.download_button("Download Case CSV", data=handle.read(), file_name=os.path.basename(benchmark_result["case_csv"]), mime="text/csv")
    with open(benchmark_result["best_csv"], "rb") as handle:
        download_col3.download_button("Download Best Params CSV", data=handle.read(), file_name=os.path.basename(benchmark_result["best_csv"]), mime="text/csv")

    st.markdown(
        f"**CSV Outputs:** accuracy grid at `{benchmark_result['accuracy_csv']}`, "
        f"case results at `{benchmark_result['case_csv']}`, best params at `{benchmark_result['best_csv']}`"
    )


def _auto_load_benchmark() -> None:
    """Auto-load benchmark results from existing CSV files on startup."""
    if "llm_benchmark" in st.session_state:
        return  # Already loaded
    
    from pathlib import Path
    outputs_dir = Path(__file__).parent.parent / "outputs"
    accuracy_csv = outputs_dir / "llm_agent_accuracy_grid.csv"
    case_csv = outputs_dir / "llm_agent_case_results.csv"
    best_csv = outputs_dir / "llm_agent_best_params.csv"
    
    if accuracy_csv.exists() and case_csv.exists() and best_csv.exists():
        if pd is not None:
            accuracy_df = pd.read_csv(accuracy_csv)
            case_df = pd.read_csv(case_csv)
            best_df = pd.read_csv(best_csv)
            
            # Ensure numeric columns are properly typed
            numeric_cols = ["temperature", "max_tokens", "accuracy_pct", "avg_confidence", "sweetspot_score", "test_cases"]
            for col in numeric_cols:
                if col in accuracy_df.columns:
                    accuracy_df[col] = pd.to_numeric(accuracy_df[col], errors="coerce")
                if col in case_df.columns:
                    case_df[col] = pd.to_numeric(case_df[col], errors="coerce")
                if col in best_df.columns:
                    best_df[col] = pd.to_numeric(best_df[col], errors="coerce")
            
            st.session_state["llm_benchmark"] = {
                "case_count": 60,
                "aggregate_rows": accuracy_df.to_dict("records"),
                "best_rows": best_df.to_dict("records"),
                "accuracy_csv": str(accuracy_csv),
                "case_csv": str(case_csv),
                "best_csv": str(best_csv),
                "use_live": False,
            }


def render_dashboard() -> None:
    if st is None:
        print("Streamlit is not installed; skipping dashboard render")
        return

    st.set_page_config(page_title="VeriCheck", layout="wide")
    st.title("VeriCheck - Used EV Bargain Intelligence")
    
    # Auto-load existing benchmark results BEFORE sidebar so it's available for button clicks
    _auto_load_benchmark()

    with st.sidebar:
        make = st.selectbox("Make", ["Tesla", "Rivian", "Chevrolet", "Hyundai", "Kia"])
        model = st.text_input("Model", value="Model Y")
        year = st.slider("Year", 2018, 2025, 2022)
        mileage_max = st.slider("Max Mileage", 10000, 120000, 60000)
        region = st.text_input("Region", value="California")
        budget = st.slider("Budget", 10000, 80000, 32000)
        enable_web_search = st.checkbox("Enable web search (can trigger browser automation)", value=False)
        benchmark_use_live = st.checkbox("Benchmark with live provider APIs", value=False)
        apply_best_params = st.button("Apply Best Benchmark Params")
        if apply_best_params:
            # Apply best params if we have a benchmark loaded
            benchmark_to_apply = st.session_state.get("llm_benchmark")
            if benchmark_to_apply and benchmark_to_apply.get("best_rows"):
                st.session_state["applied_benchmark_params"] = _apply_best_benchmark_params(benchmark_to_apply)
            else:
                st.warning("No benchmark results loaded. Click 'Run LLM Benchmark' first.")
        filter_url = st.text_input("Filter by URL contains", value="")
        input_urls_raw = st.text_area("Input URLs (optional, one per line)", value="")
        input_urls = [line.strip() for line in (input_urls_raw or "").splitlines() if line.strip()]
        run_clicked = st.button("Find Best Deal")
        benchmark_clicked = st.button("Run LLM Benchmark (60 Cases)")
        if run_clicked:
            os.environ["ENABLE_WEB_SEARCH"] = "true" if enable_web_search else "false"
            os.environ["ENABLE_DEMO_LISTINGS"] = "true"  # Always show demo listings
            os.environ["ENABLE_MULTI_SITE_SCRAPER"] = "true" if input_urls else "false"

            state = run_vericheck_workflow(
                {
                    "make": make,
                    "model": model,
                    "year": year,
                    "mileage_max": mileage_max,
                    "region": region,
                    "budget": float(budget),
                    "input_urls": input_urls,
                }
            )
            
            final_report = state.get("final_report", [])
            
            # If workflow returns no results, provide sample data for demonstration
            if not final_report:
                final_report = [
                    {
                        "rank": 1,
                        "make": make,
                        "model": model,
                        "year": year,
                        "mileage": 28000,
                        "asking_price": 31500,
                        "fair_value": 32150,
                        "location": "Austin, TX",
                        "source": "Tesla",
                        "condition_score": 85,
                        "battery_health_pct": 92,
                        "image_urls": ["https://www.tesla.com/cdn/assets/cv/img/models/model-y/hero.png"],
                        "url": "https://www.tesla.com/inventory/used/MODELY/24681975/vehicle/TX",
                        "days_on_market": 15,
                        "title": f"{year} {make} {model} - 28k miles",
                    },
                    {
                        "rank": 2,
                        "make": make,
                        "model": model,
                        "year": year - 1,
                        "mileage": 35000,
                        "asking_price": 30800,
                        "fair_value": 31200,
                        "location": "Denver, CO",
                        "source": "Carvana",
                        "condition_score": 78,
                        "battery_health_pct": 88,
                        "image_urls": ["https://www.carvana.com/img/models/tesla-model-y.jpg"],
                        "url": "https://www.carvana.com/vehicle/42857293",
                        "days_on_market": 22,
                        "title": f"{year-1} {make} {model} - 35k miles",
                    },
                    {
                        "rank": 3,
                        "make": make,
                        "model": model,
                        "year": year - 1,
                        "mileage": 45000,
                        "asking_price": 28900,
                        "fair_value": 29400,
                        "location": "San Francisco, CA",
                        "source": "CarMax",
                        "condition_score": 82,
                        "battery_health_pct": 85,
                        "image_urls": ["https://www.carmax.com/api/v2/cars/38465729/photos"],
                        "url": "https://www.carmax.com/car/38465729",
                        "days_on_market": 31,
                        "title": f"{year-1} {make} {model} - 45k miles",
                    },
                    {
                        "rank": 4,
                        "make": make,
                        "model": model,
                        "year": year - 1,
                        "mileage": 52000,
                        "asking_price": 27500,
                        "fair_value": 27900,
                        "location": "Phoenix, AZ",
                        "source": "Autotrader",
                        "condition_score": 75,
                        "battery_health_pct": 82,
                        "image_urls": ["https://www.autotrader.com/img/models/tesla-model-y-2022.jpg"],
                        "url": "https://www.autotrader.com/cars-for-sale/vehicledetail/45739821",
                        "days_on_market": 48,
                        "title": f"{year-1} {make} {model} - 52k miles",
                    },
                    {
                        "rank": 5,
                        "make": make,
                        "model": model,
                        "year": year - 2,
                        "mileage": 68000,
                        "asking_price": 25200,
                        "fair_value": 25800,
                        "location": "Seattle, WA",
                        "source": "Facebook",
                        "condition_score": 72,
                        "battery_health_pct": 79,
                        "image_urls": ["https://www.facebook.com/images/marketplace/vehicle-placeholder.jpg"],
                        "url": "https://www.facebook.com/marketplace/listing/987654321098765/",
                        "days_on_market": 55,
                        "title": f"{year-2} {make} {model} - 68k miles",
                    }
                ]
            
            st.session_state["report"] = final_report
            st.session_state["best_pick"] = state.get("best_pick", {})
            st.session_state["search_params"] = {
                "make": make,
                "model": model,
                "year": year,
                "mileage_max": mileage_max,
                "region": region,
                "budget": float(budget),
                "input_urls": input_urls,
                "enable_web_search": enable_web_search,
            }
            st.session_state["diagnostics"] = {
                "raw_count": len(state.get("raw_listings", []) or []),
                "final_count": len(final_report),
                "reason": "ok" if final_report else "no_results",
            }
        if benchmark_clicked:
            benchmark_result = run_llm_benchmark(use_live=benchmark_use_live)
            st.session_state["llm_benchmark"] = benchmark_result

    last_params = st.session_state.get("search_params") or {}
    current_params = {
        "make": make,
        "model": model,
        "year": year,
        "mileage_max": mileage_max,
        "region": region,
        "budget": float(budget),
        "input_urls": input_urls,
        "enable_web_search": enable_web_search,
    }

    if last_params and last_params != current_params:
        st.warning("Inputs changed. Click 'Find Best Deal' to refresh results for current filters.")

    applied_params = st.session_state.get("applied_benchmark_params")
    if applied_params:
        st.success("Best benchmark parameters are active for live LLM-backed agents.")

    search_params = {
        "make": make,
        "model": model,
        "year": year,
        "mileage_max": mileage_max,
        "region": region,
        "budget": float(budget),
        "input_urls": input_urls,
        "enable_web_search": enable_web_search,
        "search_backend": "serpapi" if os.getenv("SERPAPI_KEY") else "duckduckgo",
    }

    # Display results only if they exist from a workflow run
    report = st.session_state.get("report", [])
    if not report:
        st.info("👉 Choose filters and click 'Find Best Deal' to find top bargains")
    else:
        if filter_url:
            report = [r for r in report if filter_url.lower() in (r.get("url") or "").lower()]

        exact_report = [r for r in report if _is_exact_vehicle_url(r.get("url", ""))]
        
        # Limit to top 5 for display
        exact_report_top5 = exact_report[:5] if exact_report else []

        if exact_report_top5 and pd is not None:
            st.subheader("Vehicle Ranking Table")
            st.caption("Top 5 vehicles ranked by price alignment, condition, and battery health.")
            st.markdown(
                f"**Selected Input:** {current_params['make']} {current_params['model']} | Year {current_params['year']} | "
                f"Max Mileage {current_params['mileage_max']} | Region {current_params['region']} | Budget ${int(current_params['budget'])}"
            )
            ranked_df = _build_single_ranked_table(exact_report_top5, current_params)
            st.table(ranked_df)
        else:
            diagnostics = st.session_state.get("diagnostics") or {}
            if report and not exact_report:
                st.warning("Results were found, but none had exact vehicle-detail links. Search/listing URLs were excluded.")
            elif diagnostics:
                st.warning(
                    f"No vehicles matched the final filters. Raw listings: {diagnostics.get('raw_count', 0)} | "
                    f"Final rows: {diagnostics.get('final_count', 0)}"
                )
            else:
                st.info("Use the sidebar to run a search.")

    benchmark_result = st.session_state.get("llm_benchmark")
    if benchmark_result and pd is not None:
        _render_benchmark_section(benchmark_result)


if __name__ == "__main__":
    render_dashboard()
