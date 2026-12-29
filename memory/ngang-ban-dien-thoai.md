---
name: ngang-ban-dien-thoai
description: "So bản máy tính với app điện thoại phải so hai chiều từng nút; các bẫy gặp khi chép tính năng qua"
metadata:
  type: project
---
# So với bản điện thoại

- So **hai chiều**, từng màn từng nút, rồi tra trong mã; chỉ so danh sách tính năng mới là sót. Bảng: `docs/so-sanh-dien-thoai.md`.
- Trừ nền bằng một đường cong riêng cho từng màu làm thiên hà phủ kín khung ngả màu. Tối góc ống kính: một đường cong chung cho ba màu, chỉ độ dốc được có màu (`background.low`).
- Bài thử màu phải có vật phủ kín khung; vật nhỏ giữa trời không lộ ra lỗi này.
- `cv2.resize` kiểu cubic không giữ độ dốc: tính chỗ đứng của vật từ lưới hướng thì dùng lưới gốc, đừng kéo giãn (`skynames.of_art`).
