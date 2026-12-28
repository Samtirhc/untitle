# Collector

โฟลเดอร์นี้มีหน้าที่ในการ **รวบรวมและดึงข้อมูล (Data Collection)** จากแหล่งข้อมูลต่างๆ (RSS Feeds และ GDELT API) โดยดึงเฉพาะข้อมูลเมตา (หัวข้อข่าว, คำโปรย, รูปปก OG Image, เวลา, แหล่งข่าว, และลิงก์ต้นฉบับ)

## โครงสร้างไฟล์
- `config.py` — กำหนดรายการแหล่งข่าว RSS และ GDELT API พร้อมภูมิภาค หมวดหมู่ และระดับสำนักข่าว
- `fetch_news.py` — สคริปต์หลักสำหรับดึงข้อมูลและบันทึกลง `data/raw_news.json`
- `requirements.txt` — ไลบรารีที่จำเป็น

## วิธีติดตั้งและทดสอบ
```bash
pip install -r collector/requirements.txt
python collector/fetch_news.py --limit 5
```
ผลลัพธ์จะถูกบันทึกไว้ที่ `data/raw_news.json`
