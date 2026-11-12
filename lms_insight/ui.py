"""Gradio investigator UI. All data retrieval is done by the tool-backed agent."""

from __future__ import annotations

from contextlib import closing

import gradio as gr

from .agent import investigate
from .config import load_environment
from .llm import optional_llm_explanation, stream_llm_explanation
from .mock_data import SCENARIOS

SCENARIO_CHOICES = [(v["label"], k) for k, v in SCENARIOS.items()]

LIGHT_THEME_JS = """
() => {
    const url = new URL(window.location.href);
    if (url.searchParams.get("__theme") !== "light") {
        url.searchParams.set("__theme", "light");
        window.location.replace(url.href);
    }
}
"""


def on_scenario_change(case_key: str) -> tuple[str, str, str]:
    case = SCENARIOS[case_key]
    return case["student_id"], case["section_id"], case["question"]


def run_investigation(
    student_id: str, section_id: str, admin: str, question: str, llm: bool, stream_ai: bool = True
):
    try:
        result = investigate(student_id, section_id, admin, question, use_llm=False)
        obs = result["observations"]
        logs = (obs.get("at_logs", {}).get("data") or {}).get("events", [])
        log_rows = [
            [event["occurred_at"], event["action"], event["outcome"], event["process"], event["event_id"], event["correlation_id"]]
            for event in logs
        ]
        timeline = result["analysis"]["timeline"]
        timeline_rows = [[row["timestamp"], row["system"], row["event"], row["reference"]] for row in timeline]
        trace_rows = [[item["source"], item["method"], item["endpoint"], str(item["http_status"]), item["result"]] for item in result["tool_trace"]]
        outputs = (
            result["report_markdown"],
            "*Generating AI explanation…*" if llm else result["ai_explanation"],
            obs,
            timeline_rows,
            log_rows,
            trace_rows,
        )
    except ValueError as exc:
        yield f"**Invalid input:** {exc}", "", {}, [], [], []
        return
    except Exception as exc:
        # Avoid displaying stack traces or secrets in the UI.
        yield f"**Investigation could not complete ({type(exc).__name__}).** Check the local mock API.", "", {}, [], [], []
        return

    yield outputs
    if not llm:
        return

    if not stream_ai:
        explanation = optional_llm_explanation(result["student_id"], result["section_id"], result["analysis"])
        yield gr.skip(), explanation, gr.skip(), gr.skip(), gr.skip(), gr.skip()
        return

    explanation = ""
    with closing(stream_llm_explanation(result["student_id"], result["section_id"], result["analysis"])) as fragments:
        for fragment in fragments:
            explanation += fragment
            yield gr.skip(), explanation, gr.skip(), gr.skip(), gr.skip(), gr.skip()


def build_ui() -> gr.Blocks:
    load_environment()
    first = SCENARIOS["unexpected_reenrollment"]
    with gr.Blocks(title="LMS Insight | Enrollment Investigator") as demo:
        gr.Markdown(
            "# LMS Insight · Canvas Enrollment Investigator\n"
            "**Read-only local prototype.** Synthetic records only; no actual Canvas, ODIN or database connection. "
            "The demo identity picker is **not authentication**; the mock API enforces sample section scopes."
        )
        with gr.Row():
            scenario = gr.Dropdown(
                choices=SCENARIO_CHOICES,
                value="unexpected_reenrollment",
                label="Load a synthetic case",
                scale=3,
            )
            admin = gr.Dropdown(
                choices=[
                    ("AT Admin · North (sections 101, 102)", "demo-north"),
                    ("AT Admin · South (section 103)", "demo-south"),
                    ("Demo admin · All sections", "demo-all"),
                ],
                value="demo-north",
                label="Simulated admin identity",
                scale=2,
            )
        with gr.Row():
            student = gr.Textbox(label="Student ID", value=first["student_id"])
            section = gr.Textbox(label="Section ID", value=first["section_id"])
        question = gr.Textbox(label="Issue / request context (optional)", value=first["question"], lines=2)
        with gr.Row():
            llm = gr.Checkbox(label="LLM narrative (requires OPENAI_API_KEY)", value=False)
            stream_ai = gr.Checkbox(label="Stream AI explanation", value=True)
            submit = gr.Button("Investigate Enrollment", variant="primary")
        gr.Markdown("---")
        with gr.Accordion("AI explanation", open=True):
            ai_report = gr.Markdown(value="Enable **LLM narrative** and run an investigation to see an AI explanation.")
        report = gr.Markdown(label="Diagnostic report", value="Choose a case and click **Investigate Enrollment**.")
        with gr.Accordion("UTC evidence timeline", open=True):
            timeline = gr.Dataframe(headers=["Timestamp (UTC)", "System", "Evidence / event", "Reference"], interactive=False)
        with gr.Accordion("AT enrollment log records", open=True):
            at_logs = gr.Dataframe(headers=["Timestamp (UTC)", "Action", "Outcome", "Process", "Event ID", "Correlation ID"], interactive=False)
        with gr.Accordion("HTTP tool-call trace (proof of external-system requests)", open=True):
            trace = gr.Dataframe(headers=["Source", "Method", "Endpoint", "HTTP status", "Result"], interactive=False)
        with gr.Accordion("Raw API observations", open=True):
            raw = gr.JSON(label="Returned data and source errors", open=True)
        gr.Markdown(
            "**Important:** Canvas `updated_at` is a last-modification timestamp, not evidence of who enrolled a student. "
            "A logged AT success may not prove the change reached Canvas. Verify a hypothesis before taking action."
        )
        demo.load(fn=None, js=LIGHT_THEME_JS)
        scenario.change(on_scenario_change, inputs=[scenario], outputs=[student, section, question])
        submit.click(
            run_investigation,
            inputs=[student, section, admin, question, llm, stream_ai],
            outputs=[report, ai_report, raw, timeline, at_logs, trace],
            show_progress="hidden",
            stream_every=0.1,
        )
    return demo


if __name__ == "__main__":
    build_ui().launch(server_name="127.0.0.1", server_port=7860, share=False, show_error=False)
