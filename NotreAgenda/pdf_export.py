def export_pdf(events, path):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        raise RuntimeError("Le module reportlab n'est pas installé. Sur PC : pip install reportlab. L'export PDF Android sera intégré lors de la préparation APK.")
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(path, pagesize=A4)
    story = [Paragraph("Notre Agenda — Planning", styles["Title"]), Spacer(1, 16)]
    data = [["Date", "Heure", "Rendez-vous", "Personne", "Lieu", "Statut"]]
    for e in events:
        data.append([e.get("event_date",""), e.get("event_time",""), e.get("title",""),
                     e.get("person",""), e.get("place",""), e.get("status","")])
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#68439A")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#D7CBE5")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F3EFF8")]),
        ("FONTSIZE",(0,0),(-1,-1),8),("VALIGN",(0,0),(-1,-1),"TOP"),
        ("PADDING",(0,0),(-1,-1),5)
    ]))
    story.append(table)
    doc.build(story)
