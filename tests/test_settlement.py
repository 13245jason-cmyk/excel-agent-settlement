from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook

from settlement import DEFAULT_RATES, calculate_settlement, parse_report


def make_report():
    wb = Workbook()
    ws = wb.active
    ws.title = "下線代理"
    ws.append(["遊戲分類", "輸贏金額", "有效投注"])
    ws.append(["Slots", -10, 100])
    ws.append(["MiniGame", 20, 200])
    ws2 = wb.create_sheet("直屬會員")
    ws2.append(["遊戲分類", "輸贏金額", "有效投注"])
    ws2.append(["LiveCasino1", -30, 300])
    ws2.append(["LiveCasino2", 40, 400])
    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def test_parse_and_calculate_direction():
    report = parse_report(BytesIO(make_report()))
    result = calculate_settlement(report, DEFAULT_RATES, Decimal("0.8"))
    assert report["total_win_loss"] == Decimal("20")
    assert result["total_commission"] == Decimal("13.84")
    assert result["net_settlement"] == Decimal("33.84")
    assert result["final_settlement"] == Decimal("27.072")
    assert result["final_settlement"] > 0


def test_missing_required_column_is_explicit_error():
    wb = Workbook()
    ws = wb.active
    ws.title = "下線代理"
    ws.append(["遊戲分類", "輸贏金額"])
    ws2 = wb.create_sheet("直屬會員")
    ws2.append(["遊戲分類", "輸贏金額"])
    output = BytesIO()
    wb.save(output)
    try:
        parse_report(BytesIO(output.getvalue()))
    except Exception as exc:
        assert "缺少必要欄位" in str(exc)
    else:
        raise AssertionError("expected an explicit parse error")


def test_empty_report_with_explicit_zero_total_is_valid():
    wb = Workbook()
    ws = wb.active
    ws.title = "下線代理"
    ws.append(["遊戲分類", "輸贏金額", "有效投注"])
    ws.append(["總計", 0, 0])
    ws2 = wb.create_sheet("直屬會員")
    ws2.append(["遊戲分類", "輸贏金額", "有效投注"])
    output = BytesIO()
    wb.save(output)
    report = parse_report(BytesIO(output.getvalue()))
    assert report["empty_report"] is True
    assert report["total_win_loss"] == Decimal("0")


def test_only_present_game_categories_are_used():
    wb = Workbook()
    ws = wb.active
    ws.title = "下線代理"
    ws.append(["遊戲分類", "輸贏金額", "有效投注"])
    ws.append(["Slots", -10, 100])
    ws2 = wb.create_sheet("直屬會員")
    ws2.append(["遊戲分類", "輸贏金額", "有效投注"])
    output = BytesIO()
    wb.save(output)
    report = parse_report(BytesIO(output.getvalue()))
    assert set(report["games"]) == {"Slots"}
    assert "MiniGame" not in report["games"]
    assert "Casino1" not in report["games"]
    assert "Casino2" not in report["games"]


def test_chinese_game_category_aliases():
    wb = Workbook()
    ws = wb.active
    ws.title = "下線代理"
    ws.append(["代理帳號", "遊戲分類", "輸贏金額", "RTP", "有效投注"])
    ws.append(["a", "電子遊戲", -100, "90%", 1000])
    ws.append(["a", "真人娛樂1館", 50, "100%", 500])
    ws.append(["a", "真人娛樂2館", 25, "100%", 250])
    ws2 = wb.create_sheet("直屬會員")
    ws2.append(["會員帳號", "遊戲分類", "輸贏金額", "RTP", "有效投注"])
    ws2.append(["b", "電子遊戲", -20, "90%", 200])
    output = BytesIO()
    wb.save(output)
    report = parse_report(BytesIO(output.getvalue()))
    assert set(report["games"]) == {"Slots", "Casino1", "Casino2"}
    assert report["games"]["Slots"]["valid_bet"] == Decimal("1200")

