# 50krussian
Trang web này được xây dựng để giúp người Việt Nam tra cứu, học 50.000 từ vựng tiếng Nga phổ biến nhất — nay có thêm bản tiếng Anh (`?lang=en`) và tiếng Trung (`?lang=zh`).

Xem tại: https://x102.github.io/50krussian/

## Tính năng
- Tra từ: thẻ của chính từ cần tra luôn nằm đầu tiên — có trong 50k thì hiện thẻ đó, không có thì vẫn hiện thẻ riêng (kèm dịch máy khi có mạng và link tra ngoài).
- Gõ dạng chia/biến cách (книги, пошёл, шла, меня…) → tự đưa nguyên thể (книга, пойти, идти, я) lên ngay cạnh.
- Không phân biệt ё/е, bỏ dấu trọng âm khi dán vào; gõ nhầm bàn phím (rybuf → книга) hoặc phiên âm Latinh (privet → привет) sẽ được gợi ý.
- Tra ngược bằng tiếng Việt, khớp ở nghĩa chính xếp trước.
- Tiếng Trung: tra bằng chữ Hán (giản/phồn), pinyin (xuexi, xuéxí), âm Hán Việt (học tập → 学习); cụm dài được tách thành từ (我爱学习中文 → 我 + 爱 + 学习 + 中文).
- Cài như ứng dụng (PWA) và tra offline; lưu từ ★, lịch sử tra, link chia sẻ `?q=từ`, chế độ tối, nghe đọc cả trang.

## Tải dữ liệu
Web không tải cả file lớn lúc mở: chỉ tải `data/<lang>/index.json` (danh sách từ, vài trăm KB) và phần nghĩa của những thẻ đang hiện (`data/<lang>/mNNN.json`, ~400 KB/phần). Tra theo nghĩa tiếng Việt mới tải dần toàn bộ. Lưu offline toàn bộ là tuỳ chọn trong ⚙️.

Sau khi sửa dữ liệu gốc (file JSON lớn), chạy `python3 tools/split_data.py` để tạo lại các phần, rồi tăng `DATA_VERSION`/`CACHE_NAME` trong `index.html` và `CACHE` trong `sw.js`.

## Cấu trúc
| Tệp | Nội dung |
|---|---|
| `index.html` | Toàn bộ giao diện và mã |
| `russian_learning_data(5).json` | 49.998 mục: lemma, meaning (HTML), ipm, abs_frequency |
| `data/ru/`, `data/en/`, `data/zh/` | Dữ liệu web thực sự tải: `index.json` + các phần nghĩa `mNNN.json` (tạo bằng `tools/split_data.py`) |
| `data/ru_forms.txt` | ~833 nghìn dạng biến đổi → nguyên thể (tạo bằng `tools/build_ru_forms.py`) |
| `data/ru_meta.json` | `formOf` (mục không có nghĩa → nguyên thể), `kind` (tên người, họ, địa danh…) |
| `data/ru_patch.json` | Sửa tay từng mục mà không phải sửa file lớn |
| `data/en_learning_data.json` | 50.000 từ tiếng Anh: nghĩa từ từ điển Phổ thông Anh-Việt, xếp theo wordfreq (cộng cả các dạng chia) — tạo bằng `tools/build_en.py` |
| `data/en_forms.txt` | Dạng biến đổi tiếng Anh → nguyên thể (went → go), cùng định dạng với bản Nga |
| `data/zh_learning_data.json` | 50.000 từ tiếng Trung: Từ điển Trung-Việt (giản thể) + bổ sung từ mới từ CVDICT; pinyin, âm Hán Việt, cấp HSK, phồn thể — tạo bằng `tools/build_zh.py` |
| `data/zh_forms.txt` | Phồn thể → giản thể |
| `sw.js`, `manifest.webmanifest`, `icons/` | Cài app + offline |
| `vendor/` | Bootstrap 5.3.0 (để chạy offline, không phụ thuộc CDN) |

## Khi cập nhật dữ liệu
Tăng `DATA_VERSION` và `CACHE_NAME` trong `index.html`, và `CACHE` trong `sw.js` (hai tên cache phải trùng nhau), để máy người dùng tải bản mới.
