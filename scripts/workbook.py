"""Small portable XLSX writer for the application's fixed, text-only job tracker."""

from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SHEET = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
ET.register_namespace("", SHEET)
ET.register_namespace("r", REL)


def tracker_tab(rows, *, backup=False, bilingual=False):
    sheet = ET.Element(f"{{{SHEET}}}worksheet")
    views = ET.SubElement(sheet, "sheetViews")
    view = ET.SubElement(views, "sheetView", workbookViewId="0", showGridLines="0")
    ET.SubElement(view, "pane", ySplit="5", topLeftCell="A6", activePane="bottomLeft", state="frozen")
    columns = ET.SubElement(sheet, "cols")
    widths = (2, 33, 25, 16, 20, 20)
    if bilingual:
        widths += (20, 20)
    for index, width in enumerate(widths, 1):
        ET.SubElement(columns, "col", min=str(index), max=str(index), width=str(width), customWidth="1")
    data = ET.SubElement(sheet, "sheetData")
    relations = ET.Element("Relationships", xmlns=PACKAGE_REL)
    hyperlinks = ET.Element("hyperlinks")

    def row(number, values, start=2, header=False):
        line = ET.SubElement(data, "row", r=str(number), ht="30" if header else "42", customHeight="1")
        for column, value in enumerate(values, start):
            address = chr(64 + column) + str(number)
            style = "4" if header and number == 2 else "1" if header else "2"
            target = None
            if isinstance(value, tuple):
                value, target = value
                style = "3"
            cell = ET.SubElement(line, "c", r=address, s=style, t="inlineStr")
            text = ET.SubElement(ET.SubElement(cell, "is"), "t")
            text.text = str(value)
            if target:
                rid = f"rId{len(relations) + 1}"
                ET.SubElement(hyperlinks, "hyperlink", ref=address, **{f"{{{REL}}}id": rid})
                ET.SubElement(relations, "Relationship", Id=rid, Type=REL + "/hyperlink", Target=target, TargetMode="External")

    row(2, ["NightCrawler backup jobs" if backup else "NightCrawler applications"], header=True)
    row(3, ["Backup - existing résumés are for reference" if backup else "Applications - review the PDFs before applying"])
    headers = ["Job title", "Employer", "Posting", "Résumé", "Cover letter"]
    if bilingual:
        headers = ["Job title", "Employer", "Posting", "Résumé EN", "Cover letter EN", "Résumé DE", "Cover letter DE"]
    row(5, headers, header=True)

    def document_link(item, kind, label):
        target = item.get(kind)
        return (label, target) if target else ""

    resume_label = "Reuse résumé" if backup else "Open résumé"
    for number, item in enumerate(rows, 6):
        values = [item["job"]["title"], item["job"]["companyName"], ("Open posting", item["job"]["link"]),
                  document_link(item, "resume", resume_label), document_link(item, "cover_letter", "Open cover letter")]
        if bilingual:
            values.extend((document_link(item, "resume_de", resume_label), document_link(item, "cover_letter_de", "Open cover letter")))
        row(number, values)
    last_column = "H" if bilingual else "F"
    ET.SubElement(sheet, "autoFilter", ref=f"B5:{last_column}{len(rows)+5}")
    merged = ET.SubElement(sheet, "mergeCells", count="2")
    ET.SubElement(merged, "mergeCell", ref=f"B2:{last_column}2")
    ET.SubElement(merged, "mergeCell", ref=f"B3:{last_column}3")
    sheet.append(hyperlinks)
    ET.SubElement(sheet, "pageMargins", left="0.25", right="0.25", top="0.5", bottom="0.5", header="0.2", footer="0.2")
    ET.SubElement(sheet, "pageSetup", orientation="landscape", paperSize="9", fitToWidth="1", fitToHeight="0")
    return ET.tostring(sheet, encoding="utf-8", xml_declaration=True), ET.tostring(relations, encoding="utf-8", xml_declaration=True)


def write_workbook(rows, path, *, backup=None):
    main_name = "Main" if backup is not None else "Applications"
    sheet2_include = '\n<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' if backup is not None else ""
    sheet2_definition = '\n<sheet name="Backup" sheetId="2" r:id="rId3"/>' if backup is not None else ""
    sheet2_relation = f'\n<Relationship Id="rId3" Type="{REL}/worksheet" Target="worksheets/sheet2.xml"/>' if backup is not None else ""
    parts = {
        "[Content_Types].xml": f'''
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>{sheet2_include}
</Types>
''',
        "_rels/.rels": f'''
<Relationships xmlns="{PACKAGE_REL}">
<Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>
</Relationships>
''',
        "xl/workbook.xml": f'''
<workbook xmlns="{SHEET}" xmlns:r="{REL}">
<sheets>
<sheet name="{main_name}" sheetId="1" r:id="rId1"/>{sheet2_definition}
</sheets>
<calcPr calcId="0" calcMode="autoNoTable" fullCalcOnLoad="1" iterate="1" iterateCount="100" iterateDelta="0.001"/>
</workbook>
''',
        "xl/_rels/workbook.xml.rels": f'''
<Relationships xmlns="{PACKAGE_REL}">
<Relationship Id="rId1" Type="{REL}/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="{REL}/styles" Target="styles.xml"/>{sheet2_relation}
</Relationships>
''',
        "xl/styles.xml": f'''
<styleSheet xmlns="{SHEET}">
<fonts count="4">
<font>
<sz val="10"/>
<name val="Arial"/>
</font>
<font>
<b/>
<color rgb="FF254C63"/>
<sz val="10"/>
<name val="Arial"/>
</font>
<font>
<u/>
<color rgb="FF15558A"/>
<sz val="10"/>
<name val="Arial"/>
</font>
<font><b/><color rgb="FF254C63"/><sz val="14"/><name val="Arial"/></font>
</fonts>
<fills count="2">
<fill>
<patternFill patternType="none"/>
</fill>
<fill>
<patternFill patternType="gray125"/>
</fill>
</fills>
<borders count="2">
<border>
<left/>
<right/>
<top/>
<bottom/>
<diagonal/>
</border>
<border><left/><right/><top/><bottom style="thin"><color rgb="FF254C63"/></bottom><diagonal/></border>
</borders>
<cellStyleXfs count="1">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
</cellStyleXfs>
<cellXfs count="5">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyAlignment="1">
<alignment vertical="center" wrapText="1"/>
</xf>
<xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1">
<alignment vertical="center" wrapText="1"/>
</xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyAlignment="1">
<alignment vertical="center" wrapText="1"/>
</xf>
<xf numFmtId="0" fontId="3" fillId="0" borderId="1" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
</cellXfs>
<cellStyles count="1">
<cellStyle name="Normal" xfId="0" builtinId="0"/>
</cellStyles>
</styleSheet>
''',
    }
    bilingual = any("resume_de" in row for row in rows)
    main_sheet, main_links = tracker_tab(rows, bilingual=bilingual)
    parts["xl/worksheets/sheet1.xml"] = main_sheet
    parts["xl/worksheets/_rels/sheet1.xml.rels"] = main_links
    if backup is not None:
        backup_sheet, backup_links = tracker_tab(backup, backup=True, bilingual=bilingual)
        parts["xl/worksheets/sheet2.xml"] = backup_sheet
        parts["xl/worksheets/_rels/sheet2.xml.rels"] = backup_links
    with ZipFile(path, "w", ZIP_DEFLATED) as workbook:
        for name, body in parts.items():
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            workbook.writestr(info, body)
