from __future__ import annotations

import sys
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from jira_bug_skill.workflow import build_preview  # noqa: E402


def preview(row, source_kind="sheet"):
    return build_preview(
        rows=[row],
        project="YNMPECA",
        issue_type="Bug",
        include_statuses={"bug", "failed", "error"},
        labels=[],
        field_map={},
        extra_fields={},
        selection_mode="all",
        source_kind=source_kind,
        related_task_key="YNMPECA-9361",
        related_task_input="YNMPECA-9361",
    )["drafts"][0]


def sheet_row(**extra):
    row = {
        "TEST CASE ID": "TC-SUMMARY-001",
        "TEST NAME": "[Medium] [Positive] Kiểm tra dữ liệu ngày",
        "MODULE/FEATURE": "Airflow Variable",
        "TEST STEPS": "1. Truyền ngày không hợp lệ\n2. Chạy DAG",
        "EXPECTED RESULT": "Hệ thống từ chối ngày không hợp lệ",
        "ACTUAL RESULT": "Hiện tại ngày không hợp lệ, ví dụ như truyền ngày 20222-01-011 Thì vẫn chấp nhận",
    }
    row.update(extra)
    return row


class SummaryProposalTests(unittest.TestCase):
    def test_sheet_summary_puts_symptom_before_test_context(self):
        draft = preview(sheet_row())
        self.assertEqual(
            draft["payload"]["fields"]["summary"],
            "[Airflow Variable] Vẫn chấp nhận ngày không hợp lệ - case: Dữ liệu ngày",
        )
        proposal = draft["summary_proposal"]
        self.assertEqual(proposal["source"], "actual_symptom_and_testname")
        self.assertEqual(proposal["symptom_state"], "available")
        self.assertTrue(proposal["review_required"])
        self.assertIn("removed_test_intent", proposal["transformations"])
        self.assertIn("shortened_actual_symptom", proposal["transformations"])
        self.assertIn("added_component", proposal["transformations"])

    def test_when_then_is_reordered_and_technical_terms_keep_casing(self):
        draft = preview(sheet_row(**{
            "MODULE/FEATURE": "DAG Structure",
            "TEST NAME": "[Medium] [Positive] Kiểm tra luồng Airflow",
            "ACTUAL RESULT": "Khi chạy airflow thì luồng aws vẫn còn trên airflow",
        }))
        self.assertEqual(
            draft["payload"]["fields"]["summary"],
            "[DAG Structure] Luồng AWS vẫn còn trên Airflow - case: Luồng Airflow",
        )
        transformations = draft["summary_proposal"]["transformations"]
        self.assertIn("moved_outcome_before_trigger", transformations)
        self.assertIn("normalized_technical_terms", transformations)

    def test_explicit_bug_summary_has_priority_over_actual(self):
        draft = preview(sheet_row(**{
            "BUG SUMMARY": "api trả lỗi 500 khi lưu cấu hình",
            "ACTUAL RESULT": "Hiện tại dữ liệu không được lưu",
            "MODULE/FEATURE": "Backend",
        }))
        self.assertEqual(
            draft["payload"]["fields"]["summary"],
            "[Backend] API trả lỗi 500 khi lưu cấu hình",
        )
        self.assertEqual(draft["summary_proposal"]["source"], "explicit_bug_summary")

    def test_test_intent_bug_summary_falls_back_to_testname_and_actual(self):
        draft = preview(sheet_row(**{
            "BUG SUMMARY": "Kiểm tra API khi lưu cấu hình",
            "TEST NAME": "[High] [Positive] Kiểm tra lưu cấu hình",
            "ACTUAL RESULT": "Hiện tại API trả lỗi 500 khi lưu cấu hình",
            "MODULE/FEATURE": "Backend",
        }))
        self.assertEqual(
            draft["payload"]["fields"]["summary"],
            "[Backend] API trả lỗi 500 - case: Lưu cấu hình",
        )
        self.assertEqual(draft["summary_proposal"]["source"], "actual_symptom_and_testname")

    def test_rerun_context_and_contrast_are_removed_from_sheet_summary(self):
        draft = preview(sheet_row(**{
            "MODULE/FEATURE": "Label Validation",
            "TEST NAME": "Reset Brand và Model khi đổi Industry",
            "ACTUAL RESULT": (
                "Rerun đúng thao tác đổi lựa chọn: sau khi chọn Brand và Model, "
                "bỏ Brand SAMSUNG nhưng Model SAMSUNG Galaxy S21 vẫn còn. "
                "Đổi Industry sang Milk Powder thì Brand và Model được xóa."
            ),
        }))
        self.assertEqual(
            draft["payload"]["fields"]["summary"],
            "[Label Validation] Model SAMSUNG Galaxy S21 vẫn còn - case: Reset Brand và Model khi đổi Industry",
        )

        second = preview(sheet_row(**{
            "TEST CASE ID": "TC-SUMMARY-002",
            "MODULE/FEATURE": "Label Validation",
            "TEST NAME": "Giữ nguyên prefix khi thay đổi rule",
            "ACTUAL RESULT": (
                "Rerun 11/09: Rule D mặc định bật và prefix được giữ khi đổi D/M; "
                "tuy nhiên mô tả Rule M vẫn hiển thị khi Rule M tắt."
            ),
        }))
        self.assertEqual(
            second["payload"]["fields"]["summary"],
            "[Label Validation] Mô tả Rule M vẫn hiển thị - case: Giữ nguyên prefix khi thay đổi rule",
        )

    def test_review_note_actual_blocks_creation_and_keeps_title_neutral(self):
        draft = preview(sheet_row(**{
            "MODULE/FEATURE": "Label Validation",
            "TEST NAME": "[High] [Positive] Chỉ người có quyền xem mới thấy chức năng",
            "ACTUAL RESULT": "Hiện tại những case phân quyền cần xem lại",
        }))
        self.assertEqual(
            draft["payload"]["fields"]["summary"],
            "[Label Validation] Chỉ người có quyền xem mới thấy chức năng - chưa xác định triệu chứng",
        )
        proposal = draft["summary_proposal"]
        self.assertEqual(proposal["source"], "testname_pending_symptom")
        self.assertEqual(proposal["symptom_state"], "unavailable")
        self.assertEqual(proposal["symptom_issue"], "review_note")
        codes = {item["code"]: item for item in draft["quality_warnings"]}
        self.assertTrue(codes["actual_not_a_symptom"]["blocking"])
        self.assertEqual(draft["creation_state"], "needs_clarification")

    def test_not_run_question_and_empty_symptoms_are_all_pending(self):
        cases = {
            "not_run": "NOT RUN: Case lỗi dịch vụ email; cần quyền gây lỗi và kiểm tra log backend.",
            "question": "Chỗ này có phải bug không?",
            "no_observable_symptom": "Hiện tại đang bị lỗi",
            "review_note": "Hiện tại sẽ đẩy lên queue để xử lý, nên không cần phải đợi giới hạn của hệ thống",
        }
        for expected_issue, actual in cases.items():
            with self.subTest(actual=actual):
                draft = preview(sheet_row(**{
                    "MODULE/FEATURE": "Label Validation",
                    "TEST NAME": "Không cho chọn vượt giới hạn bộ lọc",
                    "ACTUAL RESULT": actual,
                }))
                proposal = draft["summary_proposal"]
                self.assertEqual(proposal["symptom_state"], "unavailable")
                self.assertEqual(proposal["symptom_issue"], expected_issue)
                self.assertEqual(
                    draft["payload"]["fields"]["summary"],
                    "[Label Validation] Không cho chọn vượt giới hạn bộ lọc - chưa xác định triệu chứng",
                )
                self.assertEqual(draft["creation_state"], "needs_clarification")

    def test_clause_with_defect_wins_over_first_clause_describing_correct_behaviour(self):
        draft = preview(sheet_row(**{
            "MODULE/FEATURE": "Label Validation",
            "TEST NAME": "[High] [Edge] Giới hạn độ dài Validate Name",
            "ACTUAL RESULT": (
                "Rerun 11/09: Input đặt maxLength=120; ký tự thứ 121 bị chặn và không hiện "
                "lỗi 121 ký tự như expected. Tên chỉ khoảng trắng bị báo lỗi."
            ),
        }))
        self.assertEqual(
            draft["payload"]["fields"]["summary"],
            "[Label Validation] Ký tự thứ 121 bị chặn và không hiện lỗi 121 ký tự như expected"
            " - case: Giới hạn độ dài Validate Name",
        )
        self.assertIn("selected_defect_clause", draft["summary_proposal"]["transformations"])

    def test_inline_code_span_is_not_split_and_context_is_dropped_before_truncating(self):
        draft = preview(sheet_row(**{
            "MODULE/FEATURE": "Label Validation",
            "TEST NAME": "Không chạy khi prefix không khớp label",
            "ACTUAL RESULT": (
                "Rerun 11/09: Prefix `AUTO_NO_LABEL_20260911` Preview=0. Run bị chặn nhưng chỉ hiện "
                "toast chung `Could not start this check. Try again.`, không nêu prefix lỗi như expected."
            ),
        }))
        summary = draft["payload"]["fields"]["summary"]
        self.assertEqual(
            summary,
            "[Label Validation] Chỉ hiện toast chung `Could not start this check. Try again.`, "
            "không nêu prefix lỗi như expected",
        )
        self.assertNotIn("...", summary)
        self.assertIn("dropped_test_context", draft["summary_proposal"]["transformations"])

    def test_chat_source_keeps_current_summary_behaviour(self):
        draft = preview({
            "Testname": "Crawler không chạy",
            "Step": "1. Bật luồng crawler",
            "Actual Result": "Hiện tại cần xem lại",
            "Expected Result": "Crawler chạy",
        }, source_kind="chat")
        self.assertEqual(draft["payload"]["fields"]["summary"], "Crawler không chạy")
        self.assertEqual(draft["summary_proposal"]["source"], "chat_testname")
        self.assertNotIn(
            "actual_not_a_symptom",
            {item["code"] for item in draft["quality_warnings"]},
        )

    def test_sheet_summary_is_limited_to_concise_policy_length(self):
        draft = preview(sheet_row(**{
            "MODULE/FEATURE": "",
            "TEST NAME": "Kiểm tra dữ liệu rất dài",
            "ACTUAL RESULT": "A" * 300,
        }))
        summary = draft["payload"]["fields"]["summary"]
        self.assertEqual(len(summary), 120)
        self.assertTrue(summary.endswith("..."))
        self.assertIn("truncated_to_jira_limit", draft["summary_proposal"]["transformations"])


if __name__ == "__main__":
    unittest.main()
