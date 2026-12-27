"""Write the two example forms. They differ in one cell."""

from pathlib import Path
from openpyxl import Workbook

HERE = Path(__file__).parent
for name, relevant in {"correct": "${imports} = 'yes'", "faulty": "${exports} = 'yes'"}.items():
    book = Workbook()
    s = book.active
    s.title = "survey"
    for row in [
        ("type", "name", "label", "relevant"),
        ("select_one yes_no", "imports", "Does this firm import goods?", None),
        ("select_one yes_no", "exports", "Does this firm export goods?", None),
        ("decimal", "import_value", "What was the value of imports last year?", relevant),
    ]:
        s.append(row)
    c = book.create_sheet("choices")
    for row in [("list_name", "name", "label"), ("yes_no", "yes", "Yes"), ("yes_no", "no", "No")]:
        c.append(row)
    t = book.create_sheet("settings")
    t.append(("form_title", "form_id"))
    t.append(("Trade module", "trade_module"))
    book.properties.creator = "Foresaid"
    book.save(HERE / f"{name}.xlsx")
