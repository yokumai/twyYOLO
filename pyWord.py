import docx
from docx.shared import Inches
from docx.shared import Pt
from docx.shared import RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from datetime import datetime, timedelta, timezone
import csv
#variable
"""
aircraft_type = "B777"
ac_rec = "HLQ"
gonotgo = "Out of Limit" #Within Limit
loc = "sth type by user"
#size = f"{13}x{15}"
#image_path = "output/image/70.00mmx166.47mm_20251115_193752_295660.png"
dam_type = "burn mark"
"""

def insert_row_csv(Aircraft_Type,AC_REG,Date,Time,Founding_Description,Damage_Type,ARR_DEP):
    writer = csv.writer(open("model/RRecord.csv", "a", newline=""))
    writer.writerow([Aircraft_Type,AC_REG,Date,Time,Founding_Description,Damage_Type,ARR_DEP])

def report_writing(output_path,image_path,awidth,aheight,aircraft_type,ac_rec,loc,arr_dep,dam_type):

    #start a new doc
    doc = docx.Document()
    #create utc+8 time
    utc8 = timezone(timedelta(hours=8))
    now_utc8 = datetime.now(utc8)
    #time format
    now_date = now_utc8.strftime("%d/%m/%Y")
    now_time = now_utc8.strftime("%H:%M:%S")
    file_time = now_utc8.strftime("%Y-%m-%d %H-%M-%S")

    #add title in word
    Head = doc.add_heading("",level=0)
    #title alignment
    Head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    #title words
    run  = Head.add_run('Aircraft Exterior Damage Report')
    #title font
    run.font.name=u'Times New Roman'
    #title color
    run.font.color.rgb = RGBColor(0,0,0)
    if awidth*1000 >= 13 or aheight*1000 >= 13:
        gonotgo = "Out of Limit"
    else:
        gonotgo = "Within Limit"

    #content with var
    para_word = f"Aircraft type: {aircraft_type}\nA/C REG: {ac_rec}\nDate: {now_time}\nFinding location: {loc}\nDamage type: {dam_type}\nSRM limitation: {gonotgo}\nDimension: {awidth*1000:.1f}x{aheight*1000:.1f}"

    # add content to word
    para = doc.add_paragraph().add_run(para_word)
    # Image with defined size

    doc.add_paragraph().add_run("Damage mapping image:")
    doc.add_picture(image_path, width=Inches(5))

    image_path = image_path.replace("\\", "/")
    doc.add_paragraph().add_run(f"\nSource destination: {image_path}")

    #content font size
    para.font.size = Pt(12)

    #file name and save
    file_name = f"AEDR_{aircraft_type}_{file_time}_{gonotgo}_{awidth*1000:.1f}x{aheight*1000:.1f}"
    save_path = f"{output_path}/{file_name}.docx"
    doc.save(save_path)

    insert_row_csv(aircraft_type,ac_rec,now_date,now_time,loc,dam_type,arr_dep)
