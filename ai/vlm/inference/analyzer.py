def analyze_document_question(extracted_text: str, question: str) -> tuple[str, list[str], float]:
    lowered_question = question.lower()

    if "renewal" in lowered_question or "gia hạn" in lowered_question:
        answer = "Điều khoản gia hạn cần được xác minh thêm theo hợp đồng cụ thể và citation nội bộ."
        bbox_refs = ["bbox:page1:100,120,460,220"]
        confidence = 0.73
    elif "invoice" in lowered_question or "hóa đơn" in lowered_question:
        answer = "Tài liệu có dấu hiệu chứa thông tin hóa đơn, cần đối soát với ERP trước khi xác nhận."
        bbox_refs = ["bbox:page1:88,240,520,300"]
        confidence = 0.77
    else:
        answer = f"Đã phân tích tài liệu: {extracted_text}"
        bbox_refs = ["bbox:page1:64,96,540,330"]
        confidence = 0.70

    return answer, bbox_refs, confidence
