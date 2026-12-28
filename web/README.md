# Web

โฟลเดอร์นี้เป็น **Mobile-first Responsive Web App** แบบ Static (ไม่ต้องใช้ Node.js หรือ Build Tool) สำหรับแสดงผลข่าวที่จัดอันดับแล้วและแผนผังความคิดเชื่อมโยงข่าว 2 โหมด

## ฟีเจอร์หลัก
- **News Feed:** แสดงข่าวเรียงตาม `ranking_score` พร้อมตัวกรองภูมิภาค, หมวดหมู่, คะแนนความน่าเชื่อถือ, และช่องค้นหา (รองรับชื่อบุคคล/องค์กรและบุคคลที่เกี่ยวข้อง)
- **Dual-Mode Mind Map:** สลับดูกราฟได้ 2 โหมด (Mode 1: Topic & Entity Clustering และ Mode 2: Cause & Effect Inference)

## วิธีทดสอบในเครื่อง
```bash
py -m http.server 8080
```
จากนั้นเปิดเบราว์เซอร์ไปที่ `http://localhost:8080/web/`
