# Analyzer

โฟลเดอร์นี้มีหน้าที่ในการ **ประมวลผลและวิเคราะห์ข้อมูล (AI Processing, Credibility & Knowledge Graph)** จากไฟล์ `data/raw_news.json`

## โครงสร้างไฟล์
- `credibility.py` — คำนวณคะแนนความน่าเชื่อถือ (Source Tiering + Cross-Verification) และ Ranking Formula
- `entities.py` — สกัดชื่อบุคคล/องค์กร และเชื่อมโยงข้อมูลกับ Wikidata API
- `graph_builder.py` — สร้างกราฟความสัมพันธ์ 2 โหมด (Mode 1: Topic & Entity Clustering, Mode 2: Cause & Effect Inference ผ่าน Gemini API)
- `run_analyzer.py` — สคริปต์หลักสำหรับรันแบบ Batch เพื่อสร้าง `data/analyzed_news.json` และ `data/knowledge_graph.json`
- `requirements.txt` — ไลบรารีที่จำเป็น

## วิธีติดตั้งและทดสอบ
```bash
pip install -r analyzer/requirements.txt
python analyzer/run_analyzer.py --limit 10 --skip-llm
```
หากต้องการเปิดใช้งาน Mode 2 (Cause & Effect) ให้ตั้งค่า `GEMINI_API_KEY` ใน Environment Variable ก่อนรัน
