"""English text of the window, by the Vietnamese it stands for (see i18n.py). Names in {braces} must stay as they are.
WINDOW: text in gui/*.py, looked up as written. ENGINE: what the engine writes to the log, errors and progress."""

WINDOW = {
    'Phiên bản {v}':
        'Version {v}',
    'Ghép ảnh':
        'Stacking',
    'Căn sao có bù méo ống kính, bỏ vệt máy bay, vệ tinh. Tấm nét được tính nhiều hơn.':
        'Star alignment with lens correction, aircraft and satellite trails removed. Sharper frames weigh more.',
    'Dark, flat và giải màu':
        'Darks, flats and demosaicing',
    'Trừ dark, chia flat, vá điểm nóng, giải màu Bayer và X-Trans.': 'Darks, flats, hot pixels, Bayer and X-Trans color.',
    'Định vị và cân màu':
        'Plate solving and color',
    'Tìm toạ độ theo hình sao, cân màu theo sao Gaia.': 'Position from the star pattern, color from Gaia stars.',
    'Gỡ nền, khử nhiễu, làm nét, tách sao':
        'Gradient removal, noise reduction, sharpening, star removal',
    'Tính từ chính ảnh, không dùng AI.': 'Computed from the picture itself, no AI.',
    'Trời ghép theo sao, đất ghép riêng.': 'Sky aligned on the stars, ground stacked on its own.',
    'Pano và mosaic':
        'Panoramas and mosaics',
    'Đặt từng tấm vào đúng chỗ trên trời rồi mới nối. Ghép xong vẫn đổi được kiểu chiếu.':
        'Each frame is placed on the sky before joining. The projection can be changed afterwards.',
    'Star trails và timelapse':
        'Star trails and timelapse',
    'Bảy kiểu vệt từ một lần ghép, khử nhấp nháy, cân chỗ đổi tốc độ và ISO.':
        'Seven trail styles from one stack, deflicker, leveling of shutter and ISO changes.',
    'Đọc file RAW':
        'Reading RAW files',
    'Thuật toán giải màu RCD':
        'RCD demosaicing algorithm',
    'Tính toán và ảnh':
        'Math and imaging',
    'Giao diện và video':
        'Interface and video',
    'Vị trí và màu của sao':
        'Star positions and colors',
    'Danh mục sao rút gọn, danh mục thiên thể, đường cong cảm biến':
        'Compact star catalog, object catalogs, sensor curves',
    'nhóm Siril':
        'the Siril team',
    'Model tô vùng đất, tải thêm nếu muốn':
        'Model that paints the land, an optional download',
    'Phần Astro Studio tự viết':
        'Written for Astro Studio',
    'Từ bản 0.3.9 app tự làm hết, từ RAW tới ảnh cuối.': 'Since 0.3.9 the app does everything itself, from RAW to the final picture.',
    'Phần dùng của người khác':
        'Work by others',
    'Giấy phép và lời cảm ơn':
        'License and thanks',
    'Tới bản 0.3.8, phần ghép ảnh, định vị và cân màu chạy bằng {siril}. Cảm ơn nhóm Siril. Astro Studio là dự án độc lập.':
        'Up to 0.3.8, stacking, solving and color calibration ran on {siril}. Thanks to the Siril team. Astro Studio is an independent project.',
    'Kiểm tra công cụ (danh mục sao, FFmpeg…)': 'Check tools (star catalogs, FFmpeg…)',
    'Đa thức': 'Polynomial',
    'vd. M42, Andromeda, NGC 7000': 'e.g. M42, Andromeda, NGC 7000',
    'Danh mục sao Gaia (định vị, PCC)': 'Gaia star catalog (plate solving, PCC)',
    'Phổ sao Gaia (SPCC)': 'Gaia star spectra (SPCC)',
    'Chạy': 'Run',
    'Dự án': 'Project',
    'Hoàn thiện': 'Finish',
    'Kiểm tra khung': 'Check frames',
    'Màu & nền': 'Color & background',
    'Nhập ảnh': 'Import',
    'Xuất ảnh': 'Export',
    'Ghép các stack': 'Combine stacks',
    'Gỡ nền sáng': 'Remove gradient',
    'Mở ảnh': 'Open image',
    'Cân màu theo sao': 'Color calibration',
    'Khử nhiễu': 'Denoise',
    'Làm nét': 'Sharpen',
    'Định vị sao': 'Plate solve',
    'Cắt viền': 'Crop edges',
    'San nền': 'Flatten sky',
    'Tách sao': 'Star removal',
    'Xoá bụi': 'Remove dust',
    'Ghép pano': 'Stitch panorama',
    'Khử tối góc': 'Remove vignetting',
    'Tách trời và đất': 'Split sky and land',
    'Căn các tấm pano': 'Align panorama',
    'Dựng khung hình': 'Build the view',
    'Phơi sáng': 'Exposure',
    '+1 là sáng gấp đôi': '+1 is twice as bright',
    'Lấy nền trời làm mốc': 'Pivots on the sky background',
    'Tương phản': 'Contrast',
    'Kéo trái để lấy lại chi tiết ở lõi quá sáng': 'Left brings back detail in a bright core',
    'Vùng sáng': 'Highlights',
    'Kéo phải để thấy phần mờ': 'Right shows the faint parts',
    'Vùng tối': 'Shadows',
    'Nền trời giữ nguyên': 'The background stays as it is',
    'Khử mù': 'Dehaze',
    'Bỏ lớp sáng phủ đều lên ảnh, màu đậm lại': 'Takes off the veil over the whole picture, colours come back',
    'Làm nổi đối tượng': 'Lift object',
    'Chỗ sáng nhất của ảnh': 'The brightest parts of the image',
    'Vùng trắng': 'Whites',
    'Chỗ tối nhất của ảnh': 'The darkest part of the picture',
    'Vùng đen': 'Blacks',
    'Kéo sáng vùng mờ': 'Stretch faint areas',
    'Càng cao càng thấy phần mờ, nhiễu cũng rõ hơn': 'Higher shows more faint parts, and more noise',
    'Nhiệt độ màu': 'Temperature',
    'Trái: lạnh · Phải: ấm': 'Left: cooler · Right: warmer',
    'Cân lục – hồng': 'Tint',
    'Trái: lục · Phải: hồng': 'Left: green · Right: magenta',
    'Tăng màu nhạt trước, màu đậm ít đổi': 'Lifts pale colors first, strong ones change little',
    'Độ tươi màu': 'Vibrance',
    'Trái hết: đen trắng': 'Far left: black and white',
    'Độ bão hoà': 'Saturation',
    'Ngả sang màu bên cạnh': 'Shifts toward the neighboring color',
    'Sắc màu': 'Hue',
    'Độ sáng': 'Luminance',
    'Rõ dải bụi, nhánh xoắn': 'Brings out dust lanes and spiral arms',
    'Độ nổi chi tiết': 'Clarity',
    'Giảm chói lõi': 'Tame bright core',
    'Để thấy chi tiết trong lõi': 'Shows the detail in the core',
    'Làm mịn vật và nền, sao giữ nguyên': 'Smooths target and background, stars stay',
    'Độ mềm chi tiết': 'Detail softness',
    'Giữ nét mép': 'Keep edges',
    'Thấp: mềm cả vân khí · Cao: chỉ mịn chỗ mờ': 'Low: softens gas texture too · High: only the faint parts',
    'Trái hết: tắt · Phải hết: sáng gấp 3': 'Far left: off · Far right: 3× brighter',
    'Độ sáng Ha': 'Ha brightness',
    'Độ mạnh của mask': 'Mask strength',
    'Kéo trái: bỏ dần từ bụi mờ, còn lại vật thể sáng · Kéo phải: nhận thêm phần mờ':
        'Left: lets go of faint dust first, down to the bright objects · Right: takes in fainter light',
    'Sắc đỏ Ha': 'Ha red tone',
    'Trái: đỏ cam · Phải: đỏ hồng': 'Left: orange red · Right: pinkish red',
    'Trái hết: tắt · Phải hết: sáng gấp đôi': 'Far left: off · Far right: twice as bright',
    'Độ sáng RGB': 'RGB brightness',
    'Bụi, tinh vân phản xạ, thân thiên hà': 'Dust, reflection nebulae, galaxies',
    'Độ bão hoà RGB': 'RGB saturation',
    'Kéo phải nếu bụi hoặc lõi thiên hà bị tính nhầm là Ha': 'Right if dust or a galaxy core is taken for Ha',
    'Ngưỡng tách Ha': 'Ha threshold',
    'Độ sáng nền': 'Background brightness',
    'Trái: lạnh · 0: xám · Phải: ấm': 'Left: cooler · 0: gray · Right: warmer',
    'Màu nền': 'Background color',
    'Khử nhiễu nền': 'Background noise reduction',
    'Vật giữ nguyên': 'The target stays as it is',
    '0: nền xám. Giảm khi nền loang màu': '0: gray background. Lower it for color patches',
    'Độ bão hoà nền': 'Background saturation',
    'Thu nhỏ sao': 'Star reduction',
    'Sao nhỏ': 'Small stars',
    '0: bỏ hết · 100: giữ nguyên': '0: none · 100: unchanged',
    '100: giữ nguyên': '100: unchanged',
    'Độ sáng sao': 'Star brightness',
    '0: sao trắng · 100: đúng màu': '0: white stars · 100: true color',
    'Độ bão hoà sao': 'Star saturation',
    'Càng cao càng thấy nhiều sao mờ': 'Higher shows more faint stars',
    'Kéo sáng sao mờ': 'Stretch faint stars',
    'Chi tiết': 'Detail',
    'Màu': 'Color',
    'Màu từng dải': 'Color mixer',
    'Ánh sáng': 'Light',
    'Tự động chỉnh nhóm {gname}': 'Adjust {gname} automatically',
    'Đo ảnh rồi đặt {names}': 'Measures the picture and sets {names}',
    'Đang đo ảnh…': 'Measuring the picture…',
    'Ảnh xem trước chưa mở xong, chờ chút rồi bấm lại.': 'The preview is still opening, try again in a moment.',
    'Không đo được ảnh: {p0}': 'Could not measure the picture: {p0}',
    'Có thanh vừa bị kéo trong lúc đo. Bấm Tự động lần nữa.': 'A slider moved while measuring. Click Automatic again.',
    '{gname}: đã vừa.': '{gname}: already fine.',
    'Tự động: {names}. Ctrl+Z để trở lại.': 'Automatic: {names}. Ctrl+Z goes back.',
    'Ảnh': 'Image',
    'Tách Ha': 'Ha separation',
    'Nền': 'Sky',
    'Nền trời': 'Sky background',
    'Bầu trời': 'Sky area',
    'Độ sáng bầu trời': 'Sky brightness',
    'Làm nổi Dải Ngân Hà': 'Enhance Milky Way',
    'Tách rõ dải sáng và các đám bụi tối': 'Separates the bright band from the dark dust',
    'Bớt quầng sáng đô thị, nhất là sát chân trời': 'Less city glow, mostly near the horizon',
    'Giảm ô nhiễm ánh sáng': 'Reduce light pollution',
    'Màu bầu trời': 'Sky color',
    'Mặt đất': 'Land area',
    '+1 là sáng gấp đôi, nhiễu cũng rõ hơn': '+1 is twice as bright, noise shows more',
    'Độ sáng mặt đất': 'Land brightness',
    'Cả ảnh': 'Whole image',
    'Kéo trái để lấy lại chỗ quá sáng': 'Left brings back areas that are too bright',
    '100: như kiểu ảnh': '100: as the look',
    '0: trời xám · 100: đủ màu của kiểu ảnh': '0: gray sky · 100: full color of the look',
    'Độ đậm màu trời': 'Sky color strength',
    '0: bỏ hết · 100: như kiểu ảnh': '0: none · 100: as the look',
    'Màu máy ghi được, kéo sáng mềm.': 'Camera color with a soft stretch.',
    'Màu thật': 'True color',
    'Trời tối xám xanh, dải màu kem, đất tối.': 'Dark blue-gray sky, cream band, dark land.',
    'Xám đá': 'Slate',
    'Trời xanh sáng, dải hồng tím, đất xám.': 'Bright blue sky, pink-purple band, gray land.',
    'Đỉnh trời tối, chân trời vàng cam, đất nâu.': 'Dark zenith, orange horizon, brown ground.',
    'Ấm': 'Warm',
    'Cam – vàng': 'Orange – yellow',
    'Hồng – cam': 'Pink – orange',
    'Tất cả màu': 'All colors',
    'Lam ngọc': 'Cyan',
    'Lam – tím': 'Blue – purple',
    'Vàng – lục': 'Yellow – green',
    'Tím – hồng': 'Purple – pink',
    'Chỉ các màu {p0}': 'Only {p0}',
    'Kéo phải để nhiễu ở nền không bị nhuộm màu': 'Right keeps background noise from taking on color',
    'Ngân Hà': 'Milky Way',
    'Trái hết: chìm vào nền · Phải: nổi hơn': 'Far left: sinks into the sky · Right: stands out more',
    'Trái: mềm · Phải: rõ dải bụi, đám sao': 'Left: softer · Right: clearer dust lanes and star clouds',
    'Trái hết: xám': 'Far left: gray',
    'Bảo vệ nền': 'Protect background',
    'Trái hết: tắt · Phải hết: sáng gấp 6': 'Far left: off · Far right: 6× brighter',
    'Độ sáng nền trời': 'Sky background brightness',
    'Màu nền trời': 'Sky background color',
    'Trái: lạnh · 0: như ảnh gốc · Phải: ấm': 'Left: cooler · 0: as shot · Right: warmer',
    'Kéo trái khi nền loang màu': 'Left when the sky has color patches',
    'Khử nhiễu nền trời': 'Sky noise reduction',
    'Gỡ nền': 'Background extraction',
    'Trừ ánh đèn đô thị và mảng loang. Dải, sao và đất giữ nguyên': 'Removes light pollution and patches. Milky Way, stars and ground stay',
    'Mức gỡ nền': 'Extraction amount',
    '100: nền đều hẳn': '100: fully even sky',
    'Ít trời trống quá, không gỡ nền được.': 'Too little empty sky to remove the background.',
    'Dải Ngân Hà và sao giữ nguyên': 'Milky Way and stars stay as they are',
    'Trái hết: sao trắng': 'Far left: white stars',
    'Kéo phải để thấy chi tiết ở núi, cây': 'Right shows detail in hills and trees',
    'Kéo trái để dịu đèn và mây sáng': 'Drag left to soften lamps and bright clouds',
    'Đất': 'Land',
    'Dải Ngân Hà có tiền cảnh': 'Milky Way with foreground',
    'mảng sáng lạ': 'unusual glow',
    'vạch sáng': 'bright streak',
    'đã bỏ': 'left out',
    'Ảnh nghi hỏng': 'Suspect frames',
    '{p0} ảnh nghi hỏng': 'Suspect frames: {p0}',
    'mở hoặc tạo dự án': 'open or create a project',
    'Chưa mở dự án': 'No project open',
    'Dừng': 'Stop',
    'Dừng bước đang chạy (Shift+F5)': 'Stop the current step (Shift+F5)',
    'Chạy tất cả': 'Run all',
    'Chạy mọi bước chưa xong (F5)': 'Run every step that is not finished (F5)',
    'Trước / sau': 'Before / after',
    'So trước và sau. Giữ phím \\ để chỉ xem ảnh trước': 'Compare before and after. Hold \\ to see only the first',
    'Chọn nơi lưu dự án': 'Choose where to save the project',
    'Cắt': 'Crop',
    'Kéo khung để cắt khi xuất': 'Drag a frame to crop on export',
    'Tỉ lệ khung cắt': 'Crop shape',
    'Tự do': 'Free',
    'Tỉ lệ gốc': 'Original shape',
    'Toàn ảnh': 'Whole',
    'Bỏ cắt: khung trùm hết ảnh': 'No crop: the frame covers the whole picture',
    'Áp dụng': 'Apply',
    'Vừa khung': 'Fit',
    'Tuyến tính': 'Linear',
    'Dễ thấy vùng mờ và sao yếu': 'Shows faint areas and dim stars',
    'Đúng tỉ lệ số điểm ảnh': 'True to the pixel counts',
    'Toạ độ và màu R G B (0–255) trên ảnh xem trước': 'Position and R G B (0–255) in the preview',
    'Toạ độ và màu điểm ảnh dưới con trỏ': 'Cursor pixel coordinates and color',
    '{x}, {y} · R {r} G {g} B {b} (xem trước 8 bit)': '{x}, {y} · R {r} G {g} B {b} (8-bit preview)',
    'Bước tiếp theo': 'Next step',
    'Xoá dự án…': 'Delete project…',
    'Dọn tệp trung gian…': 'Free up space…',
    'Đang chạy, xong mới dọn được.': 'Running. You can clean up once it is done.',
    'Còn bước chưa chạy, xong hết mới dọn được.': 'Some steps have not run. Finish them before cleaning up.',
    'Không còn gì để dọn.': 'Nothing left to clean up.',
    'Đã dọn {p0}.': 'Freed {p0}.',
    ' Còn {n} tệp đang mở ở chương trình khác.': ' {n} files are open in another program.',
    'Xoá hẳn {p0} tệp trung gian của dự án này?': 'Permanently delete {p0} of this project\'s intermediate files?',
    'Không lấy lại được từ Thùng rác.\n\nẢnh gốc, ảnh đã ghép và ảnh đã xuất vẫn giữ, vẫn kéo thanh trượt và xuất ảnh được.\n\nĐổi một bước ở giữa (san nền, khử nhiễu, tách sao…) thì phải chạy lại từ sau bước ghép.':
        'These files do not go to the Recycle Bin.\n\nThe original, stacked and exported pictures stay. The sliders and export still work.\n\nIf you change a step in between (flattening, noise reduction, star removal…), everything after stacking runs again.',
    'Dọn': 'Free up',
    'Xoá dự án': 'Delete project',
    'Huỷ': 'Cancel',
    'Dự án khác đang dùng ảnh trong này, xoá thì có thể không chạy lại được: {p0}':
        'Other projects use pictures from this one and may not run again: {p0}',
    'Đang chạy, xong mới xoá được.': 'Running. You can delete it once it is done.',
    'Không chuyển được vào Thùng rác: {p0}. Tệp có thể đang mở ở chương trình khác, hoặc ổ này không có Thùng rác.':
        'Could not move to the Recycle Bin: {p0}. A file may be open in another program, or this drive has no Recycle Bin.',
    'Đã chuyển "{name}" vào Thùng rác.': '"{name}" moved to the Recycle Bin.',
    'Stack ảnh máy ảnh': 'Stack camera frames',
    'Về trang Chạy': 'Back to Run',
    'Xem các ảnh này': 'Look at them',
    '{n} ảnh có ánh sáng lạ, dễ để lại vạch hay mảng sáng.': '{n} frames have stray light that can leave streaks or bright patches.',
    'Sang bước tiếp (Alt+→)': 'Next step (Alt+→)',
    'Tiếp: {p0}': 'Next: {p0}',
    'Ctrl+1. Ở Hoàn thiện thì xem ảnh xuất gần nhất, đủ cỡ': 'Ctrl+1. In Finish, shows the last export at full size',
    '▸ Nhật ký': '▸ Log',
    'Mở rộng nhật ký': 'Expand the log',
    ' Nhật ký': ' Log',
    '&Tệp': '&File',
    'Dự án mới…': 'New project…',
    'Mở dự án…': 'Open project…',
    'Mở thư mục dự án': 'Open project folder',
    'Thoát': 'Exit',
    '&Sửa': '&Edit',
    'Hoàn tác': 'Undo',
    'Làm lại': 'Redo',
    'Về mặc định': 'Reset',
    'So sánh trước / sau': 'Compare before / after',
    'Ẩn/hiện thanh bước': 'Show/hide step list',
    'Ẩn/hiện bảng điều khiển': 'Show/hide control panel',
    'Ẩn/hiện nhật ký': 'Show/hide log',
    '&Chạy': '&Run',
    'Lưu và xuất': 'Save and export',
    'Trợ &giúp': '&Help',
    'Khử nhiễu và làm nét': 'Denoise and sharpen',
    'Mỗi bước khoảng một phút với ảnh 24 MP.': 'About a minute per step for a 24 MP picture.',
    'Dự án cũ': 'Older project',
    'Dự án này dùng Cosmic Clarity, StarNet2, app không còn dùng nữa. Kết quả cũ vẫn giữ. Bấm nút dưới để làm lại bằng cách mới, ảnh sẽ khác đôi chút.':
        'This project used Cosmic Clarity or StarNet2, which the app has dropped. The old result stays. Click the button below to redo it the new way, the picture will differ a little.',
    'Giới thiệu {APP_NAME}': 'About {APP_NAME}',
    'Mã nguồn mở, giấy phép GPL-3.0 trở lên.': 'Open source, GPL-3.0 or later.',
    'Mã nguồn và giấy phép của các phần đi kèm: {link}': 'Source code and licenses of the bundled parts: {link}',
    'Ủng hộ tác giả': 'Support the author',
    'Ủng hộ tác giả…': 'Support the author…',
    'Mời tác giả ly cà phê?': 'Buy the author a coffee?',
    'Astro Studio miễn phí và mở mã nguồn.': 'Astro Studio is free and open source.',
    'Mã VietQR để chuyển khoản': 'VietQR code for a bank transfer',
    'Quét bằng app ngân hàng, số tiền tuỳ ý.': 'Scan with your banking app, any amount.',
    'Chép': 'Copy',
    'Chép tài khoản nhận': 'Copy the account',
    'Đã chép': 'Copied',
    'Ủng hộ từ nước ngoài…': 'Donate online…',
    'Không ủng hộ vẫn dùng đủ mọi tính năng.': 'Every feature works without a donation.',
    'Đóng': 'Close',
    'Có ánh sáng lạ, ví dụ đèn rọi vào ống kính. Tích tấm muốn bỏ.': 'Stray light, such as a lamp hitting the lens. Tick the frames to leave out.',
    'Dùng cả khung Dwarf đánh dấu "failed"': 'Also use frames Dwarf marked "failed"',
    'Ghép thêm ảnh từ máy, ống kính hay đêm khác': 'Combine images from another camera, lens or night',
    'Thêm ảnh…': 'Add images…',
    'Bỏ ảnh đang chọn': 'Remove selected',
    'Máy': 'Camera',
    'Tỉ lệ': 'Scale',
    'Khung ảnh theo:': 'Frame from:',
    'Ảnh mốc': 'Reference image',
    'Kiểu ghép:': 'Combine as:',
    'Tự động': 'Automatic',
    'Mosaic mở rộng khung cho đủ mọi ô. Ảnh mốc giữ nguyên khung của ảnh đó. Độ sáng và màu luôn theo ảnh mốc.':
        "Mosaic widens the frame to fit every tile. Reference image keeps that image's frame. Brightness and color always follow the reference.",
    'chưa biết': 'unknown',
    'Để định vị sao. Máy phổ biến thì tự điền': 'For solving. Filled in for common cameras',
    'Không biết thì để trống, trừ khi ghép pano': 'Leave empty if unknown, except for panoramas',
    'Tinh vân, thiên hà': 'Nebula, galaxy',
    'Mở': 'Open',
    ', khung cam là chỗ nghi hỏng': ', orange box marks the suspect area',
    '{name} (kéo sáng để xem{p1})': '{name} (stretched for viewing{p1})',
    '{name}: không mở được': '{name}: cannot be opened',
    'Đang tìm các ô trời…': 'Looking for tiles…',
    '{n} ô trời cạnh nhau. Stack từng ô rồi ghép.': '{n} adjacent tiles. Each is stacked, then joined.',
    '{n} ô trời cạnh nhau, Deep-sky chỉ giữ một ô. Muốn ghép hết thì chọn Pano / Mosaic.':
        '{n} adjacent tiles, Deep-sky keeps only one. Choose Pano / Mosaic to join them all.',
    'Chụp {n} hướng, chưa định vị được. Nếu là các ô cạnh nhau thì chọn Pano / Mosaic.':
        '{n} directions, not solved yet. If they are adjacent tiles, choose Pano / Mosaic.',
    'Chụp {n} hướng. Stack từng hướng rồi ghép những ô định vị được.': '{n} directions. Each is stacked, then the ones that solve are joined.',
    'Nếu mọi ảnh cùng một ô thì stack như thường.': 'If all photos show one tile, they are stacked as usual.',
    '{p0} ảnh ở vùng trời khác, nên tách ra thư mục riêng.': '{p0} photos show another field. Better move them to their own folder.',
    'Chỉ dùng nhóm Light, không cần dark, flat.': 'Only Light groups are used. No darks or flats needed.',
    'Stack có sao to, mờ (FWHM cao) thì trọng số thấp hơn.': 'A stack with large, soft stars (high FWHM) weighs less.',
    'Số sao và sai số của từng khung.': 'Stars and error of each frame.',
    'Trọng số': 'Weight',
    'Có ánh sáng lạ, dễ để lại vạch hay mảng sáng. Tích tấm muốn bỏ. Stack lại chạy từ đầu.':
        'Stray light that can leave streaks or bright patches. Tick the frames to leave out. Stacking again starts over.',
    'Stack lại': 'Stack again',
    'Chân trời': 'Horizon',
    'Nghiêng chân trời': 'Tilt horizon',
    'Kéo phải: bên phải hạ xuống': 'Right: the right side goes down',
    'Cong chân trời': 'Curve horizon',
    'Kéo phải: giữa nhô lên, hai đầu hạ xuống': 'Right: the middle rises, the ends drop',
    'Chỉ cần khi chân trời nghiêng hoặc cong. Đổi xong phải ghép lại pano.':
        'Only for a tilted or curved horizon. The panorama is stitched again after a change.',
    'Ghép lại': 'Stitch again',
    'Dự án này ghép kiểu cũ. Ghép lại từ RAW thì chọn được kiểu chiếu, khung hình, cỡ ảnh và chỉnh từng vùng. Ảnh đã xuất vẫn giữ.':
        'This project was stitched the old way. Stitch again from RAW to choose projection, framing and size, and to edit areas. Exported pictures stay.',
    'Chuyển sang cách mới': 'Switch to the new way',
    'Dựng ảnh': 'Build image',
    'Dựng lại khung, không phải căn lại các tấm': 'Renders the framing, no realigning',
    'Chọn theo phần trời đã chụp.': 'Chosen by the sky you covered.',
    'Tự chọn': 'Automatic choice',
    'Chân trời thẳng, hợp pano rộng và thấp. Gần đỉnh trời bị kéo ngang.': 'Straight horizon, for wide, low panoramas. Stretched near the zenith.',
    'Trải phẳng': 'Flat',
    'Chân trời thẳng, Dải Ngân Hà không bị bẹt. Phần trên cao to ra.':
        'Straight horizon, the Milky Way keeps its shape. The upper part grows larger.',
    'Giữ hình dạng': 'Keep shapes',
    'Chân trời cong, hợp pano nhiều tầng.': 'Curved horizon, for panoramas of several rows.',
    'Mắt cá mềm': 'Soft fisheye',
    'Toàn bầu trời': 'Full sky',
    'Đỉnh trời ở giữa, chân trời vòng quanh. Hợp khi chụp gần kín trời.': 'Zenith in the middle, horizon all around. For almost the whole sky.',
    'Lớn, 40 MP': 'Large, 40 MP',
    'Nhỏ, 12 MP': 'Small, 12 MP',
    'Rất lớn, 80 MP': 'Very large, 80 MP',
    'Vừa, 24 MP': 'Medium, 24 MP',
    'Hướng nhìn': 'View direction',
    'Tính bằng độ': 'In degrees',
    '0: chân trời ở giữa · 90: đỉnh trời ở giữa': '0: horizon in the middle · 90: zenith in the middle',
    'Độ cao tâm ảnh': 'Center altitude',
    'Kéo khung cắt trên ảnh': 'Drag a crop on the picture',
    'Kéo cạnh, góc hoặc giữa khung (C)': 'Drag an edge, a corner or the middle (C)',
    'Cắt khung ảnh': 'Crop the picture',
    'Cắt bên phải': 'Crop right',
    'Cắt bên trái': 'Crop left',
    'Phần trăm bề ngang': 'Percent of the width',
    'Cắt phía dưới': 'Crop bottom',
    'Cắt phía trên': 'Crop top',
    'Phần trăm chiều cao': 'Percent of the height',
    'Kiểu chiếu': 'Projection',
    'Kiểu chiếu của pano': 'Panorama projection',
    'Khung hình': 'Framing',
    'Giữ hết ảnh': 'Keep all',
    'Không viền': 'No borders',
    'Ảnh xuất': 'Output image',
    'Cỡ ảnh pano': 'Panorama image size',
    'San nền trời': 'Flatten the sky',
    'Bớt chênh sáng giữa các vùng trời. Ảnh xem nhanh này chưa có': 'Evens out the sky brightness. Not shown in this quick view',
    'Khung này không còn ảnh. Giảm nghiêng hoặc giảm cắt.': 'Nothing is left in this frame. Tilt or crop less.',
    'Ảnh xuất {p0}×{p1}, {p2:.0f} MP. ': 'Output {p0}×{p1}, {p2:.0f} MP. ',
    'Chưa dựng khung này.': 'This framing is not rendered yet.',
    'Đang dùng khung này.': 'This framing is in use.',
    'Không thấy ảnh RAW gốc. Nối lại ổ đĩa hoặc trả thư mục ảnh về chỗ cũ.':
        'The original RAW files are missing. Reconnect the drive or put the folder back.',
    'Lượt': 'Sweep',
    'Sai số': 'Error',
    'chỉ mặt đất': 'land only',
    'trời và đất': 'sky and land',
    'không rõ': 'unknown',
    'Chưa ghép pano. Bấm "Chạy tất cả".': 'No panorama yet. Click "Run all".',
    'Chưa có ảnh pano': 'No panorama yet',
    ' Bỏ vì không định vị được: {p0}.': ' Left out, could not be solved: {p0}.',
    'Thiếu file tạm. Bấm "Chạy tất cả" để tạo lại.': 'Temporary files are missing. Click "Run all" to make them again.',
    'Sai số tính bằng phút cung, càng nhỏ càng khớp. Vạch cam là ranh giới trời và đất.':
        'Error in arc minutes, smaller fits better. The orange line parts sky and ground.',
    'Pano đã ghép, chưa chỉnh': 'Stitched panorama, unedited',
    'Chưa tách trời và đất. Bấm "Chạy tất cả".': 'Sky and ground are not separated yet. Click "Run all".',
    'Chưa có ảnh: bấm "Chạy tất cả"': 'No image yet: click "Run all"',
    'Ảnh chưa chỉnh (tự kéo sáng)': 'Unedited picture (auto stretch)',
    'Đã tìm được Dải Ngân Hà theo sao.': 'Milky Way located by the stars.',
    'Không định vị được sao, Dải Ngân Hà tìm theo độ sáng. Vẫn chỉnh được.':
        'The stars could not be solved, so the Milky Way was located by brightness. Editing still works.',
    'Ảnh đã mở, chưa chỉnh': 'Opened image, unedited',
    'Không có ảnh xem nhanh': 'No quick view available',
    'Đổi bước nào chỉ phải chạy lại từ bước đó.': 'Change a step and only that step onwards runs again.',
    'Bước': 'Step',
    'Thời gian': 'Time',
    'Trạng thái': 'Status',
    'Đối tượng, vd. M42': 'Object, e.g. M42',
    'Tên đối tượng để định vị sao': 'Object name for plate solving',
    'Định vị lại': 'Solve again',
    'Nhiều dữ liệu nhất, cho Siril, PixInsight': 'Most data, for Siril or PixInsight',
    'JPG nhỏ': 'Small JPG',
    'Đã kéo sáng, để xem nhanh': 'Stretched, for a quick look',
    'Lưu vào thư mục output của dự án': "Save in the project's output folder",
    'Đổi nơi lưu…': 'Change folder…',
    'Xuất ảnh đã ghép': 'Export combined image',
    'Ảnh ngay sau khi ghép, chưa chỉnh': 'The picture right after stacking, unedited',
    'Mở thư mục': 'Open folder',
    'Đổi sang cách của Astro Studio': "Switch to Astro Studio's method",
    'Chạy lại từ bước đã chọn': 'Run from selected step',
    'Chọn một bước trong bảng trên trước': 'Choose a step in the table first',
    'Ảnh giữa là phần nền đã gỡ. Nếu thấy hình tinh vân hay thiên hà trong đó thì đã gỡ quá tay, nên tăng độ mượt hoặc giảm bậc.':
        'The picture shows the background that was removed. If a nebula or galaxy shows in it, too much was removed. Raise the smoothness or lower the degree.',
    'Cách gỡ nền:': 'Method:',
    'Nhận bụi mờ':
        'Take in faint dust',
    'Càng cao thì bụi mờ càng được giữ, không bị tối theo nền': 'Higher keeps fainter dust from darkening with the background',
    'Độ mềm mép mask':
        'Mask feather',
    'Trái: mép gọn · Phải: mép tan rộng': 'Left: tight edge · Right: wide, soft edge',
    'Xem mask':
        'Show mask',
    'Phủ đỏ vùng app coi là vật thể': 'Red over what the app takes as the target',
    'Giữ bụi':
        'Keep dust',
    'Chỉ gỡ dốc sáng và tối góc, giữ bụi mờ và tinh vân rộng. Nền loang phức tạp thì dùng cách khác.':
        'Removes only the gradient and dark corners, keeps faint dust and wide nebulae. For a patchy sky use another method.',
    'Tự động (Astro Studio)': 'Automatic (Astro Studio)',
    'Bậc đa thức:': 'Polynomial degree:',
    'Độ mượt:': 'Smoothness:',
    'San nền (ảnh chụp không có flat)': 'Flatten sky (shot without flats)',
    'Tự bật khi không có flat': 'On by itself when there are no flats',
    'Khử tối góc còn sót. Nên tắt khi tinh vân phủ gần kín khung.': 'Removes leftover dark corners. Turn off when a nebula almost fills the frame.',
    'Gỡ nền lại và chạy tiếp': 'Redo gradient and continue',
    'Nền trời còn loang màu. Gỡ nền kiểu Tự động thường sạch hơn.': 'The sky still changes color across the picture. The Automatic method usually leaves it cleaner.',
    'Khử viền tím': 'Defringe',
    'Bỏ quầng tím của ống kính quanh sao sáng': 'Takes the violet rim of the lens off bright stars',
    'Mở nhóm này': 'Show this group',
    'Gập nhóm này lại': 'Hide this group',
    ', đã gập': ', collapsed',
    'Kéo Độ mềm chi tiết trước': 'Move Detail softness first',
    'Kéo một thanh Ha hoặc RGB trước': 'Move an Ha or RGB slider first',
    'Nền trời còn loang màu, một phần vì flat chụp quá tối. Gỡ nền kiểu Tự động thường sạch hơn.':
        'The sky still changes color across the picture, partly because the flats are too dark. The Automatic method usually leaves it cleaner.',
    'Đổi cách gỡ nền': 'Change how the gradient is removed',
    'Định vị & cân màu': 'Plate solve & color',
    'Màu thật của máy ảnh': 'True camera colors',
    'Tách màu bị lẫn trong cảm biến, tinh vân và sao đúng màu hơn': 'Separates colors mixed in the sensor, for truer nebulae and stars',
    'Tắt nếu phần mềm khác đã chuyển màu ảnh. Bật cho dự án cũ thì màu ảnh sẽ đổi.':
        'Turn off if another program already converted the color. Turning it on for an old project changes its color.',
    'Cân màu lại và chạy tiếp': 'Redo color and continue',
    'Kiểu ảnh': 'Style',
    'Vùng chỉnh': 'Region',
    'Đường chân trời': 'Horizon line',
    'Thanh của vùng {gname}': 'Sliders for {gname}',
    'Vùng {gname}': '{gname} region',
    'Ranh giới trời và đất': 'Where sky and ground meet',
    'Xem vùng đã chọn': 'Show the selected region',
    'Phủ đỏ chỗ các thanh chỉnh tới, ảnh xuất không đổi': 'Red shows what the sliders reach, the export does not change',
    'Tô thêm hoặc tẩy bớt, mép tự mềm lại': 'Paint more on or wipe some off, the edge stays soft',
    'Khoanh lại cho sát': 'Fit to the light',
    'Ôm từng đám sao, chừa khe bụi và mây, thay cho dải rộng kiểu cũ':
        'Follows each star cloud and leaves out dust lanes and clouds, instead of the older wide stripe',
    'Đang theo vùng đã tô tay.': 'Uses the region you painted.',
    'Sao và đất đã tách lúc ghép, chỉ xem được.': 'Stars and land were separated while stacking, view only.',
    'Phần đỏ là vùng được chỉnh · Cọ thêm, Tẩy bớt · Mép tự mềm': 'Red is edited · Brush adds, Eraser removes · Soft edge',
    'Ảnh gần như không có Ha. Máy chưa độ thường không ghi được.': 'Almost no Ha here. Unmodified cameras rarely record it.',
    'Chọn màu để chỉnh: {gname}': 'Choose a color to adjust: {gname}',
    'Bỏ chỉnh sửa vừa rồi (Ctrl+Z)': 'Undo the last edit (Ctrl+Z)',
    'Làm lại chỉnh sửa vừa bỏ (Ctrl+Y)': 'Redo the last undone edit (Ctrl+Y)',
    'Trả mọi thanh về mặc định': 'Reset every slider',
    'Chỉnh ảnh gốc theo bản xem trước rồi xuất (Ctrl+R)': 'Apply the preview to the full picture and export (Ctrl+R)',
    ' Màu trời là của kiểu ảnh, không phải màu máy ghi.': ' The sky color comes from the look, not the camera.',
    'Cơ bản': 'Basic',
    'Nâng cao': 'Advanced',
    'Các thanh hay dùng': 'The common sliders',
    'Thêm các thanh ít dùng': 'Adds the less common sliders',
    'Cơ bản: chỉ các thanh hay dùng': 'Basic: only the common sliders',
    'Nâng cao: mọi thanh': 'Advanced: every slider',
    'Lớp': 'Layer',
    'Chỉ lớp này': 'This layer',
    'Chỉ hiện lớp đang chỉnh': 'Show only the layer being edited',
    'Xem cả ảnh trong lúc kéo': 'See the whole picture while dragging',
    'Đang chọn: Đỏ. Khí hydro (Ha)': 'Selected: Red. Hydrogen gas (Ha)',
    'Làm đều nền trời': 'Even out the sky background',
    'Đang cập nhật…': 'Updating…',
    'TIF 16-bit để chỉnh tiếp, JPG để chia sẻ.': '16-bit TIF for more editing, JPG for sharing.',
    'Tên tệp:': 'File name:',
    'Chất lượng JPG:': 'JPG quality:',
    'Tệp đã xuất': 'Exported files',
    'Chưa có.': 'None yet.',
    'Mở hoặc tạo dự án để xem ảnh': 'Open or create a project to see an image',
    'Chưa có ảnh': 'No image yet',
    'Sang Xuất ảnh (Alt+→). Muốn ghi chỉnh sửa vào ảnh thì bấm "Lưu và xuất"':
        'Go to Export (Alt+→). To write the edits into the picture click "Save and export"',
    ' Không có flat: app tự bù tối góc khi tách trời và đất, vết bụi vẫn còn.':
        ' No flats: the app evens out vignetting when it separates sky and land, but dust spots remain.',
    'Màu & nền…': 'Color & background…',
    'Đổi cách gỡ nền, San nền, cân màu': 'Background removal, Flatten sky, color calibration',
    'Chưa có bước nào xong': 'No finished steps yet',
    'Ảnh đã xuất lần trước': 'Previously exported image',
    'Sau bước {p0}: {p1}': 'After step {p0}: {p1}',
    'Dự án này đang chạy. Dừng hoặc chờ xong rồi mở dự án khác.': 'This project is running. Stop it or wait, then open another.',
    'Không mở được dự án: {e}. Chọn thư mục có tệp project.json.':
        'Could not open the project: {e}. Choose a folder that contains project.json.',
    'đang chạy · {p0}': 'running · {p0}',
    'lỗi, xem trang Chạy': 'error, see the Run page',
    'mất tệp trung gian': 'intermediate files missing',
    'đã đổi, cần chạy lại': 'changed, needs rerun',
    'đã nhập': 'imported',
    '{p0}/{p1} bước': '{p0}/{p1} steps',
    'lỗi, bấm để xem': 'error, click to view',
    'tất cả đã xong': 'all done',
    '{n}/{p1} bước xong': '{n}/{p1} steps done',
    'Chọn thư mục ảnh': 'Choose the image folder',
    'Chọn ảnh đã stack để ghép': 'Choose stacked images to combine',
    'Ảnh FITS (*.fit *.fits *.fts *.FIT *.FITS *.FTS)': 'FITS images (*.fit *.fits *.fts *.FIT *.FITS *.FTS)',
    'Không đọc được: ': 'Could not read: ',
    'Tự chọn: phủ rộng nhất ({auto})': 'Automatic: widest coverage ({auto})',
    '{n} ảnh': 'Images: {n}',
    '{p0} máy ({p1})': 'Cameras: {p0} ({p1})',
    '{todo} ảnh chưa định vị sao, mất vài giây mỗi ảnh': '{todo} images still to be solved, a few seconds each',
    ' Định vị xong mới biết có phải mosaic không.': ' Only then can the app tell if it is a mosaic.',
    ' {p0} ô trời cạnh nhau, sẽ ghép mosaic.': ' {p0} adjacent tiles, to be joined as a mosaic.',
    ' Các ảnh cùng một vùng trời.': ' All images show the same field.',
    ' {p0} ảnh ở vùng trời khác, không ghép vào được.': ' {p0} images show another field and cannot be added.',
    'Đang mở {p0}…': 'Opening {p0}…',
    '{p0} (tự kéo sáng)': '{p0} (auto stretch)',
    '{p0}: không mở được ({m})': '{p0}: could not be opened ({m})',
    'Chọn ít nhất hai ảnh để ghép.': 'Choose at least two images to combine.',
    'Chọn nơi lưu dự án.': 'Choose where to save the project.',
    'Thư mục này đã có dự án. Mở dự án đó hoặc chọn thư mục khác.': 'This folder already holds a project. Open it or choose another folder.',
    'Không tạo được dự án: {e}': 'Could not create the project: {e}',
    'Không thấy file hay thư mục này.': 'File or folder not found.',
    'Không đọc được: {m}': 'Could not read: {m}',
    'Loại khung': 'Frame type',
    'Loại': 'Type',
    'Nhóm': 'Group',
    'Máy ảnh': 'Camera',
    ' Không có dark: app tự xoá điểm nóng.': ' No darks: the app removes hot pixels itself.',
    ' Ảnh TIF đã có màu sẵn nên app stack thẳng.': ' TIF files are already in colour, so the app stacks them as they are.',
    ' Không có flat: tối góc được xử lý ở bước San nền, vết bụi vẫn còn.':
        ' No flats: vignetting is handled in the Flatten sky step, but dust spots remain.',
    ' Bỏ qua {p0} ảnh đã stack ({p1}{p2}); muốn xử lý ảnh đó thì chọn Ảnh đã stack.':
        ' Skipped images that are already stacked: {p0} ({p1}{p2}); to process those, choose Stacked image.',
    'Bộ lọc': 'Filter',
    'Dùng': 'Use',
    'Phiên': 'Session',
    'Phơi / gain': 'Exposure / gain',
    'Có thư mục hiệu chuẩn CALI_FRAME.': 'A CALI_FRAME calibration folder was found.',
    'Không thấy CALI_FRAME, stack sẽ không có dark và flat.': 'No CALI_FRAME, so no darks or flats.',
    'Dwarf 3: {p0} phiên. {cal}': 'Dwarf 3, sessions: {p0}. {cal}',
    'màu': 'color',
    'đơn sắc': 'mono',
    'một khung RAW, chưa stack': 'a single RAW frame, not stacked',
    ' Một tấm nên nhiều nhiễu hơn ảnh stack.': ' One frame has more noise than a stack.',
    ' Ảnh 8-bit dễ bị cháy. Nên dùng TIFF 16 hoặc 32-bit chưa kéo sáng.': ' 8-bit images clip easily. Use an unstretched 16 or 32-bit TIFF.',
    ' Phải là TIFF chưa kéo sáng.': ' The TIFF must be unstretched.',
    ' File chưa debayer nên ra ảnh đen trắng. Nên stack lại từ ảnh thô.':
        ' Not debayered, so it turns out black and white. Better stack the raw photos again.',
    ' File không ghi số khung. Nếu chỉ là một khung thì chọn thư mục ảnh thô.':
        ' The file does not say how many frames it holds. If it is a single frame, choose the raw folder.',
    'ảnh gốc': 'original image',
    'ảnh xem trước nhúng của máy': "the camera's embedded preview",
    'dựng từ RAW': 'made from the RAW file',
    'xem nhanh, kéo sáng tự động': 'quick view, auto stretch',
    '{p0} ({p1}, chưa xử lý)': '{p0} ({p1}, unprocessed)',
    '{p0}: không có ảnh xem trước': '{p0}: no preview image',
    'Tấm đầu: {p0} (ảnh xem trước của máy)': 'First frame: {p0} (camera preview)',
    'Tấm đầu: {p0} (dựng từ RAW)': 'First frame: {p0} (from RAW)',
    'Không có trong danh mục Messier/NGC/IC. Vẫn chạy được.': 'Not in the Messier/NGC/IC catalogs. It still runs.',
    ' Phiên khác bộ lọc được stack riêng rồi ghép.': ' Sessions with different filters are stacked separately, then combined.',
    'Cần ít nhất một nhóm Light.': 'At least one Light group is needed.',
    '{p0} ảnh light · {p1:.1f} GB · cần trống ~{p2} GB · chạy {p3}.{warn}': '{p0} lights · {p1:.1f} GB · needs ~{p2} GB free · takes {p3}.{warn}',
    'Ảnh đơn sắc không làm được "{MW_NAME}". Chọn loại khác.': '"{MW_NAME}" does not work with mono photos. Choose another type.',
    'Chọn ít nhất một phiên.': 'Select at least one session.',
    'Chọn cách trải pano, ảnh giữa đổi theo ngay.': 'Choose how the panorama is laid out. The picture follows at once.',
    ' (mốc)': ' (reference)',
    'Mở từ ảnh đã stack nên không có stack để kiểm tra.': 'Opened from a stacked image, so there are no stacks to check.',
    'Chưa mở ảnh': 'Image not opened yet',
    'Ảnh đã mở (tự kéo sáng)': 'Opened image (auto stretch)',
    'Chưa có stack. Bấm "Chạy tất cả".': 'No stacks yet. Click "Run all".',
    'Ghép theo toạ độ sao, lệch {p0:.2f} px (trung vị). Ảnh giữa là độ phủ.':
        'Aligned by star position, {p0:.2f} px off (median). The picture shows coverage.',
    'Mosaic {p0} ô, giữ {p1:.0f} % vùng trời đã chụp. Sao lệch nhiều nhất {p2:.2f} px. Ảnh giữa là độ phủ.':
        'Mosaic of {p0} tiles, {p1:.0f} % of the covered sky kept. Stars at most {p2:.2f} px off. The picture shows coverage.',
    ' {out} stack không ghép được, lý do ở nhật ký trang Chạy.': ' {out} stacks could not be combined. See the log on the Run page.',
    'Ảnh giữa là độ phủ, càng sáng càng nhiều khung. Viền phủ dưới 45% bị cắt.':
        'The picture shows coverage, brighter means more frames. Edges below 45% are cut.',
    'Chưa có ảnh độ phủ': 'No coverage image yet',
    'Độ phủ của ảnh ghép': 'Coverage of the combined image',
    '○ chưa chạy': '○ not run',
    '● cần chạy lại': '● needs rerun',
    '✕ lỗi': '✕ error',
    '– đã tắt': '– switched off',
    '! bỏ qua': '! skipped',
    '◐ đang chạy': '◐ running',
    '{p0} bị lỗi: {p1}': '{p0} failed: {p1}',
    '\nSửa xong bấm "Chạy tất cả", app chạy tiếp từ bước lỗi.': '\nFix it and click "Run all" to go on from the failed step.',
    'Không định vị được sao nên app cân màu theo sao trong ảnh. Muốn chuẩn hơn thì nhập tên đối tượng rồi bấm "Định vị lại".':
        'The stars could not be solved, so color follows the stars in the picture. For better color enter the target name and click "Solve again".',
    'Lần trước chưa có danh mục sao nên app cân màu theo sao trong ảnh. ':
        'There was no star catalog last time, so color follows the stars in the picture. ',
    'Tải danh mục ở dưới rồi định vị lại.': 'Download the catalog below, then solve again.',
    'Giờ có rồi, bấm "Định vị lại".': 'It is here now, click "Solve again".',
    'ảnh đã stack': 'stacked image',
    'Lưu vào: {p0}': 'Save in: {p0}',
    'output của dự án': "the project's output folder",
    'Đang xuất…': 'Exporting…',
    '\nFITS và TIF chưa kéo sáng nên nhìn tối.': '\nFITS and TIF are not stretched, so they look dark.',
    '\nTệp có từ trước khi đổi thiết lập.': '\nMade before the settings changed.',
    'Chưa có tệp {what}.': 'No {what} files yet.',
    'Ghép xong app tự xuất các tệp này.': 'Exported on its own once stacking is done.',
    'Pano đã ghép': 'Stitched panorama',
    'Ảnh đã stack': 'Stacked image',
    'Xuất pano đã ghép': 'Export stitched panorama',
    'Xuất ảnh đã stack': 'Export stacked image',
    'Nơi lưu ảnh đã ghép': 'Folder for the combined image',
    'Không xuất được: {error}': 'Could not export: {error}',
    'Đã xuất vào {p0}': 'Exported to {p0}',
    'Đã có danh mục sao Gaia': 'The Gaia star catalog is ready',
    'Không có "{name}" trong danh mục. Thử tên kiểu M42, NGC 7000.': '"{name}" is not in the catalog. Try a name like M42 or NGC 7000.',
    'Đang xuất ảnh đã ghép, xong rồi bấm lại.': 'Exporting the stacked image. Click again when it is done.',
    'Đang chuẩn bị…': 'Preparing…',
    'Đã dừng. Lần sau chạy lại bước đang dở.': 'Stopped. The unfinished step starts over next time.',
    'Có lỗi, xem trang Chạy': 'Something went wrong, see the Run page',
    'Đang chạy: {name}': 'Running: {name}',
    'còn ~{p0} phút': '~{p0} min left',
    'sắp xong': 'almost done',
    '  (bước {p0}/{p1})': '  (step {p0}/{p1})',
    '◐ đang chạy {p0}{p1}%': '◐ running {p0}{p1}%',
    'Đã xong hết các bước': 'All steps done',
    'Chạy bị ngắt (mã {code})': 'The run was interrupted (code {code})',
    'Chạy bị ngắt (mã {code}): {p1}': 'The run was interrupted (code {code}): {p1}',
    'Đã cân màu lúc tách trời và đất, chỉnh tiếp ở Hoàn thiện.': 'Color was balanced when sky and ground were separated. Edit it in Finish.',
    'Đã cân màu lúc ghép, chỉnh tiếp ở Hoàn thiện.': 'Color was balanced while stacking. Edit it in Finish.',
    'Chưa chạy bước gỡ nền': 'The gradient step has not run yet',
    'Phần nền đã gỡ, phóng đại lên. Càng vàng là nền càng sáng': 'Removed background, amplified. The yellower, the brighter it was',
    'Tâm ảnh RA {p0:.3f}°, Dec {p1:.3f}°': 'Image center RA {p0:.3f}°, Dec {p1:.3f}°',
    'Cảm biến {p0}, bộ lọc {p1}': 'Sensor {p0}, filter {p1}',
    '! không định vị được, đã bỏ qua': '! could not be located, skipped',
    'Định vị sao: ': 'Plate solve: ',
    '✓ thành công': '✓ succeeded',
    'Cân màu theo màu sao (PCC): ': 'Color from star colors (PCC): ',
    'Cân màu theo sao trong ảnh: ': 'Color from the stars in the image: ',
    'Cân màu theo nền trời: ': 'Color from the sky background: ',
    'Ảnh đơn sắc, không cân màu: ': 'Mono image, no color calibration: ',
    'Cân màu theo phổ sao (SPCC): ': 'Color from star spectra (SPCC): ',
    '✓ đã áp dụng': '✓ applied',
    'Chừa tinh vân, thiên hà ra rồi gỡ ánh đèn và tối góc. Tinh vân phủ gần kín khung thì tăng độ mượt.':
        'Leaves nebulae and galaxies alone and removes light pollution and dark corners. Raise the smoothness if a nebula almost fills the frame.',
    'An toàn khi vật phủ gần kín khung, nhưng không gỡ được tối góc hay nền cong.':
        'Safe when the target almost fills the frame, but leaves dark corners and curved gradients.',
    'Dự án này không có bước hoàn thiện': 'This project has no finish step',
    ' Ảnh đã xuất vẫn còn.': ' Exported images are still there.',
    'Thiếu file tạm của {p0} bước.{kept} Bấm "Chạy tất cả" để tạo lại':
        'Temporary files of {p0} steps are missing.{kept} Click "Run all" to make them again',
    ', lần trước mất {p0}.': ', it took {p0} last time.',
    'Chưa có ảnh. Bấm "Chạy tất cả".': 'No picture yet. Click "Run all".',
    'Đang chạy các bước trước, xong là chỉnh được.': 'Earlier steps are running. You can edit once they are done.',
    'Chưa có ảnh để chỉnh': 'No image to edit yet',
    'Đang mở ảnh xem trước…': 'Opening the preview…',
    'Không tạo được ảnh xem trước: {p0}': 'Could not create the preview: {p0}',
    'Chỉnh cả ảnh': 'Adjusts the whole image',
    'Ánh đỏ của khí hydro trong tinh vân.': 'Red light of hydrogen in nebulae.',
    'Bụi, tinh vân phản xạ, thân thiên hà.': 'Dust, reflection nebulae, galaxies.',
    'Vật được làm tối cho dễ nhìn nền.': 'The target is dimmed to show the background.',
    ', đã chỉnh': ', adjusted',
    'Lớp {name}': '{name} layer',
    'Bụi, lõi thiên hà': 'Dust, galaxy cores',
    'Khí hydro (Ha)': 'Hydrogen gas (Ha)',
    'Sao già, lõi thiên hà': 'Old stars, galaxy cores',
    'Khí oxy (OIII), tinh vân hành tinh': 'Oxygen gas (OIII), planetary nebulae',
    'Thường là nhiễu màu, nên giảm': 'Usually color noise, so reduce it',
    'Nền trời xanh lạnh': 'Cool blue sky background',
    'Tinh vân phản xạ, nhánh xoắn': 'Reflection nebulae, spiral arms',
    'Chỗ Ha lẫn OIII': 'Where Ha and OIII mix',
    'Đang chọn: {p0}. {p1}': 'Selected: {p0}. {p1}',
    'Lớp {p0}': '{p0} layer',
    'Vùng {p0}': '{p0} region',
    'Xem trước': 'Preview',
    'Đang chạy, xong mới xuất được.': 'Running. You can export once it is done.',
    'Đây là bản thu nhỏ. Bấm "Lưu và xuất" để làm trên ảnh gốc.': 'This is a small preview. Click "Save and export" for the full picture.',
    'lần xuất gần nhất': 'latest export',
    ', chưa cắt viền': ', edges not cropped',
    'Ảnh đầy đủ {p0}×{p1} ({when})': 'Full image {p0}×{p1} ({when})',
    ', chưa có chỉnh sửa mới': ', without the latest edits',
    'Chưa xuất ảnh': 'Not exported yet',
    'Ảnh đã xuất': 'Exported image',
    'Kiểm tra công cụ:': 'Checking tools:',
    ' (có {n}/48 vùng trời, vùng khác cân màu bằng PCC)': ' ({n}/48 sky regions present, the others use PCC for color)',
    ' (không có, không bắt buộc)': ' (not installed, optional)',
    '✕ THIẾU': '✕ MISSING',
    'Thiếu công cụ: ': 'Missing tools: ',
    'Đủ công cụ, sẵn sàng chạy': 'All tools found, ready to run',
    'Dự án đang chạy. Dừng và đóng app?': 'The project is running. Stop it and close the app?',
    'Bước đang dở sẽ phải chạy lại từ đầu.': 'The unfinished step will start over.',
    'Dừng và đóng': 'Stop and close',
    'Chạy tiếp': 'Keep running',
    'Có sẵn': 'Solved',
    'App sẽ định vị': 'App will solve it',
    'App tự dò': 'App will find it',
    '{sec:.0f} giây': '{sec:.0f} s',
    '{p0:.0f} phút': '{p0:.0f} min',
    '{p0} giờ {p1} phút': '{p0} h {p1} min',
    'không đọc được một tệp ảnh, có thể tải dở. ': 'one image file cannot be read, maybe an incomplete download. ',
    'thiếu tệp. ': 'a file is missing. ',
    'máy hết bộ nhớ (RAM). Tắt bớt app khác rồi bấm "Chạy tất cả": app làm tiếp từ bước này.':
        'the computer ran out of memory (RAM). Close other apps, then press "Run all": the app goes on from this step.',
    'Có lỗi ở thao tác vừa rồi ({p0}: {e}). Chi tiết trong Nhật ký.': 'That did not work ({p0}: {e}). See the log for details.',
    'Chưa có danh mục sao Gaia. Cần nó để ghép pano, mosaic, ảnh nhiều máy và cân màu chuẩn. Ảnh thường vẫn chạy được.':
        'The Gaia star catalog is missing. Panoramas, mosaics, photos from several cameras and accurate color need it. Other photos work without it.',
    'Mất mạng, đang thử lại…': 'No connection, trying again…',
    'Đang giải nén {p0}%': 'Unpacking {p0}%',
    'Đã tải {p0} / {p1}': 'Downloaded {p0} / {p1}',
    ' · còn khoảng {p0} phút': ' · about {p0} min left',
    ' · sắp xong': ' · almost done',
    'Tải không được: {e}': 'Download failed: {e}',
    'Đang nối tới {p0}…': 'Connecting to {p0}…',
    'Đang kiểm tra {p0}%': 'Checking {p0}%',
    'Có bản mới {v}': 'Version {v} is available',
    'Có bản mới {v}, xem ở trang Dự án': 'Version {v} is available, see the Project page',
    'Đang dùng bản mới nhất ({v})': 'You have the newest version ({v})',
    'Đang kiểm tra bản mới…': 'Checking for updates…',
    'Kiểm tra bản mới…': 'Check for updates…',
    'Tự kiểm tra bản mới khi mở app': 'Check for updates at startup',
    'Đã cập nhật lên bản {v}': 'Updated to version {v}',
    'Tiến độ tải bản mới': 'Update download progress',
    'Ẩn tới lần mở app sau, vẫn có trong menu Trợ giúp': 'Hide until the next start, still in the Help menu',
    'Tải tệp mới ở trang của app rồi thay tệp cũ.': "Download the new file from the app's page and replace the old one.",
    'Tải bản mới ở trang của app rồi chép đè vào thư mục Ứng dụng.':
        "Get the new version from the app's page and put it in the Applications folder in place of this one.",
    'Bản này không tự cài được. Tải bộ cài ở trang của app.': "This copy cannot update itself. Get the installer from the app's page.",
    'Tải xong. App sẽ đóng, cài 1–2 phút rồi tự mở lại.': 'Downloaded. The app closes, installs for 1–2 minutes and reopens.',
    'Đang dùng bản {v}.': 'You have version {v}.',
    'Mở trang tải': 'Open download page',
    'Cài và mở lại': 'Install and restart',
    'Tải bản mới ({p0})': 'Download update ({p0})',
    'App đang bận. Xong rồi bấm lại để cài.': 'The app is busy. Click again when it is done to install.',
    'Windows không cho mở tệp cài ({e}). Mở lại app rồi thử lại, hoặc tải ở {p0}':
        'Windows blocked the installer ({e}). Restart the app and try again, or download it at {p0}',
    'Đang dừng…': 'Stopping…',
    'Tiến độ tải danh mục sao': 'Star catalog download progress',
    'Dừng tải': 'Stop download',
    'Đã tải {p0} / {p1}, tải tiếp được.': '{p0} of {p1} downloaded, can be resumed.',
    'Tải một lần {p0} từ zenodo.org (Gaia DR4). Ổ đĩa cần trống {p1}.': 'One download of {p0} from zenodo.org (Gaia DR4). Needs {p1} of free space.',
    'Tải danh mục sao ({p0})': 'Download star catalog ({p0})',
    'Tải tiếp': 'Continue download',
    'Ảnh xem trước': 'Preview image',
    'Trước': 'Before',
    'Đỉnh nền trời (R, G, B): ': 'Sky background peak (R, G, B): ',
    'chưa chạy': 'not run',
    'đang chạy': 'running',
    'cần chạy lại': 'needs rerun',
    'lỗi': 'error',
    'Các bước': 'Steps',
    'Vàng': 'Yellow',
    'Đỏ': 'Red',
    'Lục': 'Green',
    'Hồng tím': 'Magenta',
    'Tím': 'Purple',
    'Dải màu': 'Color ranges',
    'Đang chọn: {p0}. Mũi tên trái/phải để đổi.': 'Selected: {p0}. Left/right arrows to change.',
    'Mặc định: {value}. Nhấp đúp để trả về': 'Default: {value}. Double-click to reset',
    'Sao': 'Stars',
    'Xanh lam': 'Blue',
    '&Xem': '&View',
    'Xem': 'View',
    'Xem 100%': 'View 100%',
    'Cho Photoshop, Lightroom': 'For Photoshop, Lightroom',
    'Tên vật thể ghi lên ảnh': 'Object names written on images',
    'OpenNGC của Mattia Verga, CC BY-SA 4.0': 'OpenNGC by Mattia Verga, CC BY-SA 4.0',
    'Trắng': 'White',
    'Đen': 'Black',
    'Của app': "The app's",
    'Của tôi': 'My own',
    'Không': 'None',
    'Ghi lên ảnh JPG': 'Write on the JPG',
    'Tên ảnh, máy, tiêu cự, số tấm, ISO, ngày, nơi chụp, người chụp. Không thêm vào TIF':
        'Title, camera, focal length, frames, ISO, date, place, photographer. Not added to TIF',
    'Thanh thông tin:': 'Info bar:',
    'Tên ảnh:': 'Title:',
    'Nơi chụp:': 'Place:',
    'Người chụp:': 'Photographer:',
    'Logo:': 'Logo:',
    'Chọn ảnh logo…': 'Choose logo image…',
    'Chọn ảnh logo': 'Choose logo image',
    'Ghi tên vật thể lên ảnh': 'Write object names on the image',
    'Thiên hà, tinh vân, cụm sao, sao sáng. Ảnh phải định vị được': 'Galaxies, nebulae, clusters, bright stars. The picture must be solved',
    'Chưa ghi được tên vật thể vì ảnh chưa định vị được.': 'Names cannot be added, the picture is not solved.',
    'Không đọc được logo này.': 'This logo cannot be read.',
    'Xem thử ảnh xuất': 'Preview of the export',
    'Xem thử, bản thu nhỏ': 'Small preview',
    'Đang dựng ảnh xem thử…': 'Drawing the preview…',
    'Khung': 'Frame',
    'xong': 'done',
    '✓ xong': '✓ done',
    'Cam': 'Orange',
    'Lam': 'Blue',
    'Sau': 'After',
    'Ghep': 'Combined',
    '_ghep': '_combined',
    'Du_an': 'Project',
    ' · {p0} khung': ' · {p0} frames',
    '{p0} khung': '{p0} frames',
    'Đồng hành cùng nhiếp ảnh gia': "The astrophotographer's companion",
    'Khởi động lại để đổi ngôn ngữ?': 'Restart the app to change the language?',
    'Dự án đang mở vẫn giữ nguyên.': 'The open project stays as it is.',
    'Khởi động lại': 'Restart now',
    'Để sau': 'Later',
    'Đã lưu, đổi từ lần mở app sau.': 'Saved, takes effect the next time the app starts.',
    'Ghép vệt sao':
        'Star trails',
    'Vệt sao':
        'Trails',
    'Độ sáng vệt':
        'Trail brightness',
    'Vệt mờ':
        'Faint trails',
    'Kéo trái: chỉ còn vệt của sao sáng': 'Left: only the trails of bright stars',
    'Độ bão hoà vệt':
        'Trail saturation',
    'Màu thật của từng ngôi sao': 'The true color of each star',
    'Đuôi sao chổi':
        'Comet tail',
    'Trái: sáng ở đầu vệt · Phải: sáng ở cuối vệt': 'Left: bright at the start · Right: bright at the end',
    'Thon hai đầu':
        'Tapered ends',
    'Mờ dần ở cả hai đầu': 'Fades at both ends',
    'Nét đứt':
        'Dashed',
    'Chia vệt thành nhiều nét ngắn': 'Cuts trails into short dashes',
    'Sao ở cuối vệt':
        'Star at the end',
    'Sao sáng rõ ở cuối, vệt phía sau dịu đi': 'A bright star at the end, a softer trail behind',
    'Vệt sao giữ nguyên': 'The trails stay as they are',
    'Độ bão hoà nền trời':
        'Sky saturation',
    'Trái hết: nền xám': 'Far left: gray sky',
    'Độ bão hoà mặt đất':
        'Land saturation',
    'Giữ ánh đèn rọi':
        'Keep light painting',
    'Đèn, xe hay người chỉ có trong vài tấm. Kéo phải để giữ lại': 'Lamps, cars or people seen in only a few frames. Right keeps them',
    'Liền mạch':
        'Continuous',
    'Sáng đều từ đầu tới cuối.': 'Even from start to end.',
    'Sao chổi':
        'Comet',
    'Mờ ở đầu, sáng dần về cuối vệt.': 'Faint at first, brighter toward the end.',
    'Sáng ở giữa, tan dần hai đầu.': 'Bright in the middle, fading at both ends.',
    'Sao kéo đuôi':
        'Star with a tail',
    'Sao rõ ở cuối, kéo theo vệt dịu.': 'A clear star at the end of a soft trail.',
    'Vệt là chuỗi nét ngắn.': 'Trails made of short dashes.',
    'Cân trắng':
        'White balance',
    'Nhiệt độ màu trời':
        'Sky temperature',
    'Lục – hồng trời':
        'Sky tint',
    'Nhiệt độ màu đất':
        'Ground temperature',
    'Trái: lạnh · 0: màu máy ghi · Phải: ấm': 'Left: cooler · 0: camera color · Right: warmer',
    'Lục – hồng đất':
        'Ground tint',
    'Trái: lục · 0: màu máy ghi · Phải: hồng': 'Left: green · 0: camera color · Right: magenta',
    'Màu sao':
        'Star colour',
    'Trả màu cho vệt đã cháy trắng': 'Gives color back to burnt-out trails',
    'Đầu to':
        'Bigger heads',
    'Cuối vệt nở tròn, sao càng sáng càng to': 'The trail ends in a round head, larger for brighter stars',
    'Thon vệt':
        'Thinner where faint',
    'Vệt mờ tới đâu nhỏ tới đó. Dùng cùng Đuôi sao chổi hoặc Thon hai đầu': 'Trails narrow as they fade. Use with Comet tail or Tapered ends',
    'Tối giản':
        'Minimal',
    'Chỉ giữ vệt của sao sáng.': 'Only the trails of bright stars.',
    'Xoá vệt vệ tinh, máy bay':
        'Remove satellite and aircraft trails',
    'Vệt sao cần ít nhất 5 ảnh liên tục.': 'Star trails need at least 5 photos in a row.',
    'Vạch cam là ranh giới trời và đất, vệt sao chỉ nằm phía trên.': 'The orange line parts sky and ground. Trails stay above it.',
    'Chưa ghép vệt sao. Bấm "Chạy tất cả".': 'No trails yet. Click "Run all".',
    'Chưa có ảnh vệt sao':
        'No star trail image yet',
    '{n} ảnh trong {m:.0f} phút, vệt dài khoảng {d:.0f}°.': '{n} photos in {m:.0f} minutes, trails of about {d:.0f}°.',
    'Nghỉ khoảng {s:.1f} giây giữa hai ảnh.': 'About {s:.1f} s between photos.',
    'Nghỉ lâu nên vệt dễ đứt. Lần sau tắt khử nhiễu phơi sáng lâu trong máy.':
        'Long pauses can break the trails. Turn off long exposure noise reduction in the camera next time.',
    'Vệt hở {n} chỗ do máy ngừng chụp.': '{n} gaps in the trails where the camera stopped.',
    'Đã xoá {n} vệt vệ tinh, máy bay.':
        '{n} satellite or aircraft trails removed.',
    'Vệt sao đã ghép, chưa chỉnh': 'Combined trails, unedited',
    'Kiểu vệt':
        'Trail style',
    'Tự chỉnh':
        'Custom',
    'Các thanh đang ở mức riêng.': 'Custom slider values.',
    'Chuỗi ảnh':
        'Series',
    'Tách ở chỗ ngừng chụp, vì máy có thể đã xoay hướng khác': 'Split where shooting paused, the camera may have been turned',
    '{n} ảnh · {a} đến {b} · {s:g} giây':
        '{n} frames · {a} to {b} · {s:g} s',
    'Tất cả {n} ảnh Light':
        'All {n} Light frames',
    'Mặc định (1600 px)':
        'Default (1600 px)',
    'Cỡ gốc':
        'Original size',
    'Cỡ JPG web:':
        'Web JPG size:',
    'Cỡ cạnh dài JPG web':
        'Web JPG long edge',
    'Cạnh dài tối đa': 'Longest side at most',
    'Định dạng':
        'Formats',
    'Để chỉnh tiếp trong Photoshop, Lightroom': 'For more editing in Photoshop or Lightroom',
    'JPG gốc':
        'Full JPG',
    'Đủ độ phân giải': 'Full resolution',
    'JPG web':
        'Web JPG',
    'Bản nhẹ để chia sẻ': 'Light copy for sharing',
    'Thư mục lưu':
        'Save folder',
    'Chọn thư mục…':
        'Choose folder…',
    'Chọn thư mục xuất ảnh':
        'Choose export folder',
    'Chọn ít nhất một định dạng.': 'Choose at least one format.',
    'Hoàn thiện xong mới tính được dung lượng.': 'The size is known after Finish.',
    'Khoảng {p0} ({n} tệp)': 'About {p0} ({n} files)',
    'Pano Ngân Hà':
        'Milky Way panorama',
    'Dải Ngân Hà':
        'Milky Way',
    'đang đo…':
        'measuring…',
    'Thu gọn / mở rộng thanh bước':
        'Collapse / expand step rail',
    'Hoàn tất trong {p0}':
        'Finished in {p0}',
    'Xong bước trong {p0}':
        'Step done in {p0}',
    'Bỏ qua (đã có): {p0}':
        'Skipped (cached): {p0}',
    'Bắt đầu chạy {name} ({n} bước)':
        'Starting {name} ({n} steps)',
    'Trời':
        'Sky',
    'Nhóm':
        'Group',
    'Thanh của nhóm {gname}': '{gname} sliders',
    'Nhóm {gname}':
        '{gname} group',
    'Công thức':
        'Recipes',
    'Lưu hoặc dùng lại một bộ thanh trượt': 'Save or reuse a set of sliders',
    'Lưu công thức hiện tại…':
        'Save current recipe…',
    'Lưu công thức':
        'Save recipe',
    'Tên công thức:':
        'Recipe name:',
    'Chưa có công thức nào':
        'No recipes yet',
    'Xoá công thức':
        'Delete recipe',
    'Đã lưu công thức "{name}".':
        'Saved recipe "{name}".',
    'Đã xoá công thức "{name}".':
        'Deleted recipe "{name}".',
    'Tệp công thức bị hỏng, tệp cũ vẫn giữ ({p0}).': 'The recipe file is damaged, the old one was kept ({p0}).',
    'Không lưu được công thức: {p0}':
        'Could not save recipe: {p0}',
    'Không tìm thấy công thức "{name}".':
        'Recipe "{name}" not found.',
    'Đánh dấu vết bụi để xoá khi xuất': 'Mark dust to remove on export',
    'Bấm vết bụi để xoá · lăn chuột để đổi cỡ': 'Click dust to remove it · scroll to resize',
    '{n} vết bụi · bấm lại để bỏ': '{n} spots · click again to undo',
    'Cỡ:':
        'Size:',
    'Cỡ vòng xoá bụi':
        'Dust circle size',
    'Xoá hết':
        'Clear all',
    'Bỏ mọi vết đã đánh dấu': 'Clear all marks',
    'Báo cháy':
        'Clipping',
    'Tô đỏ chỗ cháy sáng, tô lam chỗ đen kịt (J)': 'Clipped highlights in red, clipped blacks in blue (J)',
    'Báo cháy sáng và chết đen':
        'Highlight and shadow clipping warning',
    'Báo cháy / chết đen':
        'Highlight / shadow clipping',
    # timelapse
    'FFmpeg (xuất video timelapse)':
        'FFmpeg (timelapse video export)',
    'Chuẩn bị timelapse':
        'Prepare timelapse',
    'Xuất video':
        'Export video',
    'Biểu đồ độ sáng timelapse':
        'Timelapse luminance chart',
    'Chưa có dữ liệu':
        'No data yet',
    'Chuỗi ảnh JPG/TIF: {n} tấm.':
        'JPG/TIF sequence: {n} frames.',
    'Ảnh đầu tiên: {p0}':
        'First frame: {p0}',
    'Timelapse cần ít nhất 5 ảnh liên tục.': 'A timelapse needs at least 5 photos in a row.',
    'Timelapse thường':
        'Standard timelapse',
    'Sao là điểm tròn, trôi theo thời gian.': 'Round stars drifting with time.',
    'Vệt sao mọc dần':
        'Growing star trails',
    'Vệt sao dài dần từ đầu tới cuối video.': 'Trails grow from the start to the end of the video.',
    'Mỗi sao kéo một đuôi ngắn mờ dần.': 'Each star drags a short fading tail.',
    'Chuyển động':
        'Motion',
    'Độ dài đuôi sao':
        'Trail length',
    'Tính bằng số khung hình': 'In frames',
    'Độ sáng vệt sao':
        'Trail brightness',
    'Mờ dần vệt cũ':
        'Fade old trails',
    'Cho kiểu mọc dần. Kéo phải thì vệt cũ mờ bớt': 'For growing trails. Right fades the older part',
    'Phóng to / thu nhỏ':
        'Zoom',
    'Trái: thu dần ra · Phải: phóng dần vào': 'Left: zooms out · Right: zooms in',
    'Lia ngang':
        'Pan horizontal',
    'Trái: lia sang trái · Phải: lia sang phải': 'Left: pans left · Right: pans right',
    'Lia dọc':
        'Pan vertical',
    'Trái: lia lên · Phải: lia xuống': 'Left: pans up · Right: pans down',
    'Độ mượt tăng tốc':
        'Easing',
    '0: đều tay · 100: chậm ở đầu và cuối': '0: steady · 100: slow at both ends',
    'Nhấp nháy':
        'Deflicker',
    'Khử nhấp nháy':
        'Deflicker strength',
    'San đều độ sáng giữa các khung': 'Evens the brightness between frames',
    'Độ mượt đường sáng':
        'Smoothing',
    'Càng cao càng mượt': 'Higher is smoother',
    'Khử bước nhảy sáng':
        'Holy Grail leveling',
    'Cân chỗ đổi phơi sáng, ISO (Holy Grail)': 'Levels exposure and ISO changes (Holy Grail)',
    'Ổn định cân trắng':
        'White balance deflicker',
    'Bớt nháy màu trời giữa các khung': 'Less sky color flicker between frames',
    'Độ bão hoà bầu trời':
        'Sky saturation',
    'Động':
        'Motion',
    'Nhấp':
        'Flicker',
    'Khung video:':
        'Video frame:',
    '9:16 (dọc)':
        '9:16 (vertical)',
    'Bỏ khung sương trùm':
        'Leave out fogged-in frames',
    'Bỏ khung bị sương, chớp hay đèn pha làm video nháy. Mây trôi và đoạn sương dài vẫn giữ':
        'Drops frames where fog, lightning or headlights make the video flash. Drifting clouds and long fog stay',
    'Bỏ đèn rọi vào cảnh':
        'Remove lamps lighting the scene',
    'Thay chỗ bị đèn pin, đèn xe rọi bằng khung gần nhất': 'Replaces areas lit by torches or cars with the nearest frame',
    'Đang tìm khung bị đèn rọi…': 'Looking for frames lit by lamps…',
    'Đã sửa {n} khung bị đèn rọi.':
        'Mended {n} frames with a lamp on the land.',
    'Không có khung nào bị đèn rọi.': 'No frames lit by lamps.',
    'Không có khung nào bị sương trùm.': 'No frames covered by fog.',
    'Đã bỏ {n} khung: {p0}.':
        'Left out {n} frames: {p0}.',
    '{n} khung bị sương trùm kín: {p0}.': '{n} frames covered by fog: {p0}.',
    'đã bỏ bằng tay': 'left out by hand',
    'Bỏ khung {i}':
        'Leave out frame {i}',
    'Dùng lại khung {i}':
        'Use frame {i} again',
    'Bỏ từ đầu tới đây':
        'Leave out up to here',
    'Bỏ từ đây tới hết':
        'Leave out from here on',
    'Dùng lại hết':
        'Use all again',
    'Đã bỏ tay {n} khung: {p0}.':
        'Taken out by hand, {n} frames: {p0}.',
    'Bỏ khung đang xem khỏi video. Bấm lần nữa để dùng lại': 'Leaves this frame out of the video. Click again to use it',
    'Ở nửa đầu: bỏ từ đầu tới đây · Ở nửa sau: bỏ từ đây tới hết':
        'First half: drops from the start to here · Second half: drops from here to the end',
    'Video cần ít nhất 2 khung.': 'The video needs at least 2 frames.',
    'đã bỏ vì sương': 'left out for fog',
    'Bám lõi Ngân Hà':
        'Follow the Milky Way core',
    'Khung hình đi theo để lõi Ngân Hà luôn ở giữa': 'The frame moves to keep the Milky Way core in the middle',
    'Phóng gần khi bám':
        'Zoom while following',
    'Càng gần càng có chỗ để đi theo lõi': 'Closer leaves more room to follow the core',
    'Đang tìm lõi Ngân Hà…': 'Looking for the Milky Way core…',
    'Độ bão hoà của dải': 'Saturation of the band',
    'Chỗ sáng là vùng các thanh Ngân Hà chỉnh tới': 'The bright area is what the Milky Way sliders change',
    'Chưa chỉnh riêng được: {p0}.': 'Cannot be adjusted on its own: {p0}.',
    'Đang tìm Dải Ngân Hà, lần đầu khoảng nửa phút…': 'Looking for the Milky Way, about half a minute the first time…',
    'Chưa bám được: {p0}.':
        'Not following: {p0}.',
    'Nối nhiều đêm':
        'Join several nights',
    'Nối thêm dự án timelapse đã chạy xong. Màu theo từng đêm, chuyển động và khung hình theo dự án này.':
        'Add finished timelapse projects. Each night keeps its color, motion and framing follow this project.',
    'Các đêm theo thứ tự phát':
        'Nights in playing order',
    'Thêm đêm…':
        'Add night…',
    'Lên':
        'Up',
    'Xuống':
        'Down',
    'Bỏ đêm':
        'Remove',
    'Phát sớm hơn': 'Play earlier',
    'Phát muộn hơn': 'Play later',
    'Bỏ khỏi video, dự án vẫn còn': 'Take out of the video, the project stays',
    'Chuyển cảnh (khung):':
        'Dissolve (frames):',
    'Số khung chuyển cảnh giữa hai đêm':
        'Frames of the dissolve between two nights',
    'Số khung để hai đêm hoà vào nhau. 0: cắt thẳng. Tối đa 1/3 đêm ngắn nhất':
        'Frames in which two nights blend. 0: straight cut. At most 1/3 of the shortest night',
    'chưa sẵn sàng':
        'not ready',
    '{n} khung':
        '{n} frames',
    'dự án này':
        'this project',
    'Chọn thư mục dự án…':
        'Choose project folder…',
    'Chọn dự án timelapse để nối':
        'Choose a timelapse project to join',
    'Đêm này đã có trong video.':
        'This night is already in the video.',
    'Kiểu timelapse':
        'Timelapse mode',
    'Tạo Timelapse từ bộ ảnh này…':
        'Create Timelapse from these frames…',
    'Dùng lại bộ ảnh của dự án này': 'Uses the photos of this project',
    'Chọn nơi lưu dự án Timelapse':
        'Choose folder for Timelapse project',
    'Phơi sáng hoặc ISO đổi giữa chừng (Holy Grail). Kéo "Khử bước nhảy sáng" để cân.':
        'Exposure or ISO changes along the way (Holy Grail). Use "Holy Grail leveling" to even it out.',
    '▶ Phát':
        '▶ Play',
    '⏸ Dừng':
        '⏸ Pause',
    'Phát hoặc tạm dừng': 'Play or pause',
    'Vị trí khung timelapse':
        'Timelapse frame position',
    'Mốc trước': 'Previous keyframe',
    '+ Mốc':
        '+ Key',
    'Xoá mốc':
        'Remove key',
    'Ghi màu ở khung này làm mốc. Sau đó kéo ở khung khác là tự thêm mốc':
        'Keeps the color of this frame as a keyframe. After that, moving a slider on another frame adds one there',
    'Mốc tiếp theo': 'Next keyframe',
    '{n} mốc':
        '{n} keys',
    'Khung {i}/{n}':
        'Frame {i}/{n}',
    '720p (xem nhanh)':
        '720p (fast)',
    '16:9 (lấp đầy)':
        '16:9 (fill)',
    'Giữ tỉ lệ ảnh gốc':
        'Original aspect ratio',
    'Cao':
        'High',
    'Chuẩn':
        'Normal',
    'Nhẹ':
        'Web / small',
    'Độ phân giải:':
        'Resolution:',
    'Độ phân giải video':
        'Video resolution',
    'Tỉ lệ khung:':
        'Aspect ratio:',
    'Tỉ lệ khung video':
        'Video aspect ratio',
    'Tốc độ khung:':
        'Frame rate:',
    'Tốc độ khung hình':
        'Frame rate',
    'Chất lượng:':
        'Quality:',
    'Chất lượng nén video':
        'Video compression quality',
    'Giữ chuỗi ảnh đã chỉnh':
        'Keep graded image sequence',
    'Lưu thêm từng khung JPG đã chỉnh': 'Also saves every edited frame as JPG',
    'Cần cài FFmpeg để xuất MP4.': 'FFmpeg is needed to export MP4.',
    'Mở video':
        'Open video',
    'Chuẩn bị timelapse xong mới tính được dung lượng.': 'The size is known once the timelapse is prepared.',
    '{a} đến {b}':
        '{a} to {b}',
    '{w}×{h} · {n} khung · {dur:.1f} giây · khoảng {sz}': '{w}×{h} · {n} frames · {dur:.1f} s · about {sz}',
    'Xuất video MP4, có thể kèm chuỗi ảnh đã chỉnh.': 'MP4 video, with the edited frames if you want them.',
    'Xem trước video':
        'Video preview',
    'Chưa xuất video':
        'No video exported yet',
    'Giữ tiền cảnh': 'Keep the foreground',
    'Đất ghép riêng nên giữ nét': 'The ground is stacked on its own and stays sharp',
    'Cỡ cọ': 'Brush size',
    'Phím [ và ] để đổi cỡ': 'Keys [ and ] change the size',
    'Xoá hết': 'Clear all',
    'Xoá mọi nét đã tô': 'Remove everything painted',
    'Xem sáng hơn': 'Brighter view',
    'Để nhìn rõ lúc tô, ảnh không đổi': 'To see better while painting, the picture does not change',
    'Cọ': 'Brush',
    'Tẩy': 'Eraser',
    'Tô thêm vùng đất': 'Paint more land',
    'Xoá chỗ tô nhầm': 'Erase what should not be painted',
    'Xem và tải…': 'See and get…',
    'Mở danh sách model AI': 'Open the list of AI models',
    'AI tô đất': 'Paint land with AI',
    'AI tô lại': 'Paint again with AI',
    'AI tìm bầu trời rồi tô phần còn lại': 'AI finds the sky and paints the rest',
    'Thay mọi nét đã tô': 'Replaces everything painted',
    'Model AI tô sẵn phần đất. Tải một lần, {p0}.': 'The AI model paints the ground for you. One download, {p0}.',
    'Chỗ nào lem thì sửa bằng Cọ hoặc Tẩy.': 'Fix any spill with Brush or Eraser.',
    'AI không thấy đất. Có đất thì tô bằng Cọ.': 'The AI found no ground. If there is some, paint it with Brush.',
    'AI không tìm ra bầu trời. Tô đất bằng Cọ.': 'The AI could not find the sky. Paint the ground with Brush.',
    'Đang tải model. {p0}': 'Downloading the model. {p0}',
    'Model AI tải thêm': 'AI models',
    'Model AI tải thêm…': 'AI models…',
    'Tìm vùng đất cho "Giữ tiền cảnh", timelapse và vệt sao. Nút "Khoanh cả vật" tô cả cây, lều hay tinh vân bằng một lần bấm. Cây trơ cành thì lấy cả trời giữa các cành.':
        'Finds the ground for "Keep the foreground", timelapses and trails. "Whole object" paints a tree, tent or nebula in one click. Bare trees include the sky between the branches.',
    'Chạy ngay trên máy, ảnh không gửi đi đâu. Không tải vẫn dùng app được.':
        'Runs on this computer, no photo is sent anywhere. The app works without it.',
    'Không dùng được cho ảnh bán hay chụp thuê.': 'Not for pictures you sell or are paid for.',
    'Của {by}, giấy phép {licence}. {link}': 'By {by}, {licence} licence. {link}',
    'Tải': 'Download',
    'Trang của model': 'Page of the model',
    'Tiến độ tải {p0}': 'Download of {p0}',
    'Tải {p0}, {p1}': 'Download {p0}, {p1}',
    'Xoá khỏi máy': 'Remove from this computer',
    'Đã có trên máy.': 'On this computer.',
    'Không xoá được: {e}': 'Could not remove it: {e}',
    'AI bị lỗi: {e}': 'AI error: {e}',
    'Tô kín phần đất cần giữ. Lăn chuột để phóng, giữ chuột phải để kéo ảnh.':
        'Paint all the ground you want to keep. Scroll to zoom, hold the right button to move.',
    'Tô gần kín ảnh, không còn trời để ghép. Tẩy bớt.': 'Almost everything is painted, no sky is left to stack. Erase some.',
    'Đã tô {p0:.0f} % ảnh.': '{p0:.0f} % of the picture painted.',
    'Màu giữ như ảnh gốc, chỉnh ở Hoàn thiện.': 'Original color, edit it in Finish.',
    'Chọn phần đất cần giữ nét.': 'Choose the ground to keep sharp.',
    'Dự án này làm kiểu cũ, app tự đoán vùng đất và tự chỉnh màu. Bấm nút dưới để ghép lại, chỉ giữ vùng đã tô.':
        'An older project, where the app guessed the ground and set the color. Click the button below to stack again and keep only what you painted.',
    'Lưu và ghép lại': 'Save and stack again',
    'Tô vùng đất cần giữ': 'Paint the land to keep',
    'Ảnh đã ghép, chưa chỉnh': 'Stacked image, unedited',
    'Chưa tô xong vùng đất. Tô lên ảnh hoặc bỏ tích "Giữ tiền cảnh".': 'The ground is not painted yet. Paint it or untick "Keep the foreground".',
    'Pano Ngân Hà': 'Milky Way panorama',
    'Ống góc rộng, xoay máy sau mỗi tấm': 'Wide lens, camera turned after every frame',
    'Mosaic deep-sky': 'Deep-sky mosaic',
    'Ống dài, mỗi ô trời chụp nhiều tấm': 'Long lens, many frames per tile',
    'Các khung chụp nhiều hướng. Muốn ảnh rộng thì chọn Pano / Mosaic.':
        'The frames point in different directions. For a wide picture choose Pano / Mosaic.',
    'Đường cong':
        'Curve',
    'Về thẳng':
        'Straighten',
    'Bỏ mọi điểm của đường này': 'Remove every point of this curve',
    'Kênh {p0}, {n} điểm.':
        'Channel {p0}, {n} points.',
    'Bấm để thêm điểm, kéo để chỉnh, nhấp đúp để bỏ':
        'Click to add a point, drag to adjust, double-click to remove',
    'Cả ba kênh màu': 'All three channels',
    'Vào {p0} · Ra {p1}':
        'In {p0} · Out {p1}',
    'Đường cong của {name}': 'Curve for {name}',
    'Chỉ kênh {p0}': '{p0} channel only',
    'Chấm điểm trung tính':
        'Pick a neutral point',
    'Bấm chỗ đáng ra màu xám hoặc trắng (đá, mây, tuyết) để hết ám màu': 'Click something gray or white (rock, cloud, snow) to remove the color cast',
    'Đã cân. Ctrl+Z để trở lại.': 'Balanced. Ctrl+Z to undo.',
    'Chỗ này ám màu mạnh quá, chọn chỗ khác.': 'The color cast is too strong here, choose another spot.',
    'Kéo phải để thấy chi tiết chỗ tối': 'Right shows detail in dark areas',
    'Bấm chỗ đáng ra màu xám hoặc trắng. Esc để thôi.': 'Click a spot that should be gray or white. Esc to stop.',
    'Chỗ này tối quá, chọn chỗ sáng hơn.': 'Too dark here, choose a brighter spot.',
    'Góc nhìn ngang':
        'Horizontal field of view',
    'Góc nhìn dọc':
        'Vertical field of view',
    'Nét đứt cam ở độ cao 0': 'Dashed orange line at altitude 0',
    'Vẽ mép và số của từng tấm. Bấm một dòng trong bảng để tô nổi': 'Edges and number of each frame. Click a table row to highlight one',
    'Góc nhìn':
        'View',
    'Bỏ nghiêng và cong đã chỉnh tay': 'Clear the tilt and curve set by hand',
    'Nhìn lại vào giữa phần đã chụp':
        'Look at the middle of what was shot again',
    'Khung lớn nhất không có góc trống':
        'The largest frame with no empty corners',
    'Đủ mọi chỗ đã chụp, góc trống để đen': 'Everything you shot, empty corners in black',
    'Tự kéo khung, chỗ không có ảnh để đen': 'Your own frame, empty areas in black',
    'Rộng × cao':
        'Width × height',
    'Khi xem':
        'While viewing',
    'Viền từng tấm':
        'Photo outlines',
    'Để dễ canh khung, ảnh xuất không đổi': 'To frame more easily, the export does not change',
    'Cân thẳng':
        'Level',
    'Về giữa':
        'Centre',
    'Gõ số để đặt khung tự do':
        'Type a number to set a free frame',
    '{name} · hướng {az:.0f}° · nghiêng {roll:.1f}° · cong {pitch:.1f}° · góc nhìn {w:.0f}° × {h:.0f}°':
        '{name} · direction {az:.0f}° · tilt {roll:.1f}° · bend {pitch:.1f}° · field of view {w:.0f}° × {h:.0f}°',
    'Soi loang':
        'Find blotches',
    'Soi loang màu':
        'Find colour blotches',
    'Phóng đại chênh lệch màu để tìm chỗ loang, vệt ghép (L)': 'Exaggerate color differences to find patches and seams (L)',
    'Cân màu giữa các tấm':
        'Match colour between photos',
    'Cân theo chân trời': 'Level along the horizon',
    'Cân theo chân trời…': 'Level along the horizon…',
    'Bấm vài điểm dọc chân trời, pano tự thẳng lại (G)': 'Click points along the horizon and the panorama levels itself (G)',
    'Lớp cho Photoshop': 'Layers for Photoshop',
    'Trời và tiền cảnh thành hai ảnh riêng': 'Sky and foreground as two pictures',
    'Hai tệp TIF khớp lên ảnh chính': 'Two TIF files that fit the main picture',
    'Từng tấm thành lớp': 'Every photo as a layer',
    'Mỗi tấm một tệp TIF, nằm đúng chỗ trong pano': 'One TIF per frame, in its place in the panorama',
    'Chỗ trống trong suốt': 'Transparent empty areas',
    'Góc không có ảnh thì trong suốt thay vì đen, ở tệp TIF': 'Empty corners transparent instead of black, in TIF files',
    'Các lớp chưa có chỉnh sửa ở Hoàn thiện.': 'The layers do not include edits from Finish.',
    '{p0}: {p1} tấm': '{p0}: {p1} photos',
    'Bật khi pano loang màu hoặc thấy vệt ghép': 'Turn on for patchy color or visible seams',
    'Kéo ảnh để xoay, giữ Shift để nghiêng, lăn chuột để phóng. Bấm một chỗ để biết là tấm nào.':
        'Drag to turn, hold Shift to tilt, scroll to zoom. Click a spot to see which frame it is from.',
    'Cỡ sao': 'Star size',
    'Sai số tính bằng phút cung, cỡ sao tính bằng điểm ảnh. Càng nhỏ càng tốt.': 'Error in arc minutes, star size in pixels. Smaller is better.',
    ' Các điểm trên chân trời lệch nhau {p0:.1f}°.': ' The horizon points differ by {p0:.1f}°.',
    'Tấm trước ở chỗ này': 'Previous photo at this place',
    'Tấm sau ở chỗ này': 'Next photo at this place',
    'Mở tấm này': 'Open photo',
    'Xem riêng tấm này, tô phần muốn giữ hoặc bỏ': 'See this photo alone and paint what to keep or drop',
    'Bỏ tấm này': 'Leave out',
    'Không dùng tấm này, trừ chỗ không có tấm khác. Bấm lại để dùng':
        'Do not use this frame unless nothing else covers the spot. Click again to use it',
    'Xong': 'Done',
    'Bỏ mọi điểm đã bấm': 'Remove all points',
    'Đang vẽ từ ảnh gốc…': 'Drawing from the original photos…',
    'Bỏ': 'Drop',
    'Giữ': 'Keep',
    'Chỗ tô đỏ lấy từ tấm khác. Cho máy bay, đèn xe, người đi qua': 'Red areas come from another frame. For aircraft, car lights, people',
    'Chỗ tô xanh chỉ lấy từ tấm này': 'Green areas come only from this frame',
    'Xoá nét đã tô': 'Erases what was painted',
    'đã tô': 'painted',
    'Dùng lại': 'Use again',
    'Bấm vài điểm dọc chân trời, càng xa nhau càng chuẩn. Bấm lại để bỏ.':
        'Click a few points along the horizon, the further apart the better. Click again to remove.',
    '{p0}, chưa chỉnh. Giữ chuột phải để kéo ảnh.': '{p0}, unedited. Hold the right button to move.',
    'Các điểm không cùng một chân trời, chưa cân được.': 'The points are not on one horizon, nothing was changed.',
    'tấm {p0} / {p1} ở đây': 'frame {p0} of {p1} here',
    'sao to gấp {p0:.1f} lần tấm khác': 'stars {p0:.1f}× as large as in other photos',
    '{p0} điểm, cần ít nhất 2.': '{p0} points, at least 2 needed.',
    '{p0} điểm. Bấm Áp dụng để cân.': '{p0} points. Click Apply to level.',
    'mềm': 'soft',
    'Sao to hơn hẳn, có thể mềm hoặc rung: {p0}. Bấm vào dòng đó để xem.': 'Much larger stars, maybe soft or shaken: {p0}. Click the row to look.',
    'Độ sáng vật':
        'Object brightness',
    'Độ bão hoà vật':
        'Object saturation',
    'Nhiệt độ màu vật':
        'Object temperature',
    'Chi tiết vật':
        'Object detail',
    'Trái: mềm · Phải: rõ vân khí, dải bụi': 'Left: softer · Right: clearer gas and dust lanes',
    'Mép mềm':
        'Soft edge',
    'Trái: sát mép đã tô · Phải: tan dần ra ngoài': 'Left: tight to the painted edge · Right: fades outward',
    'Bỏ mọi chỗ đã sửa': 'Clear all fixes',
    'Sửa vùng đất…':
        'Correct the land…',
    'Tô lại chỗ app lấy nhầm trời thành đất, hay sót mái nhà, cành cây': 'Repaint where sky was taken as ground, or a roof or branch was missed',
    'Đang theo vùng đất đã tô tay.': 'Using the ground you painted.',
    'Các vật chỉnh riêng':
        'Objects adjusted on their own',
    'Chọn theo tên':
        'Choose by name',
    'Tinh vân, thiên hà có trong ảnh. App khoanh sẵn để sửa lại': 'Nebulae and galaxies in the picture, outlined for you to adjust',
    'Tô trên ảnh…':
        'Paint on the picture…',
    'Tô bằng cọ, hoặc bấm cho AI khoanh': 'Paint with the brush, or click to let the AI outline it',
    'Về vùng app tìm':
        'Back to what the app found',
    'Sửa vùng…':
        'Edit area…',
    'Tô thêm hoặc tẩy bớt': 'Paint more or erase',
    'Không chỉnh riêng vật này nữa': 'Stop editing this object on its own',
    'Khoanh theo cỡ {name} trong danh mục. Sửa bằng Cọ, Tẩy.': 'Outlined from the catalog size of {name}. Fix with Brush or Eraser.',
    'Phần tô màu là đất · Cọ thêm, Tẩy bớt · Giữ chuột phải để dời ảnh':
        'Tinted is ground · Brush adds, Eraser removes · Hold the right button to move',
    'Tô lên vật muốn chỉnh riêng · Giữ chuột phải để dời ảnh':
        'Paint over the object you want to adjust · Hold the right button to move the picture',
    'Ảnh xem trước chưa mở xong':
        'The preview is not open yet',
    'Ảnh chưa định vị nên chưa tra được tên': 'Not solved, so names cannot be looked up',
    'Không có vật nào đủ lớn': 'Nothing large enough',
    'Vật {n}':
        'Object {n}',
    'Vật':
        'Object',
    'Chỉnh riêng từng tinh vân, thiên hà.': 'Edit one nebula or galaxy at a time.',
    'Khoanh cả vật':
        'Whole object',
    'Bấm lên cây, lều, tinh vân… để tô cả vật. Cầm Tẩy thì xoá cả vật': 'Click a tree, tent or nebula to paint all of it. With Eraser it is removed',
    'Khi AI khoanh rộng quá': 'When the outline is too wide',
    'Khi AI khoanh hẹp quá': 'When the outline is too narrow',
    'AI đang khoanh, vài giây…': 'The AI is outlining, a few seconds…',
    'Nhỏ hơn':
        'Smaller',
    'Lớn hơn':
        'Larger',
    'Bấm lên vật cần khoanh. Kéo để dời ảnh.':
        'Click the object to outline. Drag to move the picture.',
    'Chưa đúng cỡ thì bấm Nhỏ hơn, Lớn hơn. Lem thì sửa bằng Cọ, Tẩy.': 'Wrong size? Click Smaller or Larger. Fix any spill with Brush or Eraser.',
    'Lem thì sửa bằng Cọ, Tẩy.': 'Fix any spill with Brush or Eraser.',
    'AI không khoanh được. Tô bằng Cọ.': 'The AI could not outline it. Paint it with Brush.',
    # app.py
    'Tới trang Chạy': 'Go to the Run page',
    # entry.py
    'Kéo ảnh vào đây': 'Drop photos here',
    'hoặc': 'or',
    'Kéo ảnh khác vào, hoặc': 'Drop other photos, or',
    'Chọn ảnh…': 'Choose photos…',
    'Chọn cả thư mục…': 'Choose a whole folder…',
    'RAW, FITS, TIF, Dwarf 3, Seestar': 'RAW, FITS, TIF, Dwarf 3, Seestar',
    'Đọc ảnh': 'Reading photos',
    'Thả để nhập': 'Drop to import',
    'Đang tìm ảnh…': 'Looking for photos…',
    'Đang đọc {name}': 'Reading {name}',
    'Đã bỏ lần đọc {name}.': 'Stopped reading {name}.',
    'Đã đọc {n} / {m} ảnh': '{n} / {m} photos read',
    # landbrush.py
    'Sửa vùng đất': 'Edit the land',
    'Bật khi ảnh có cây, núi, nhà. Tắt thì đất chỉnh chung với trời.':
        'Turn on for trees, mountains or buildings. Otherwise the ground is edited with the sky.',
    'Bật khi ảnh có cây, núi, nhà. Tắt thì đất hơi nhoè.': 'Turn on for trees, mountains or buildings. Otherwise the ground is slightly blurred.',
    'Không có ảnh xem trước để tô. Tắt đi để chạy.': 'There is no preview to paint on. Turn this off to run.',
    'AI đang tìm mép trời…': 'AI is finding the edge of the sky…',
    'AI chỉ thấy {p0:.0f} % là đất. Tắt đi cũng được.': 'The AI sees only {p0:.0f} % ground. You can turn this off.',
    # importform.py
    'Tinh vân, thiên hà, cụm sao': 'Nebulae, galaxies, star clusters',
    'Ghép nhiều tấm cùng hướng': 'Many frames in one direction',
    'Nối đường đi của sao thành vệt': 'Star paths joined into trails',
    'Bỏ qua bước ghép, chỉnh luôn': 'Skip stacking, go straight to editing',
    'Ghép chuỗi ảnh thành video': 'A photo sequence made into video',
    'Ghép nhiều hướng thành ảnh rộng': 'Many directions, one wide picture',
    'Đổi ảnh…': 'Change photos…',
    'Đổi…': 'Change…',
    'Đổi mục làm thành': 'Change what to make',
    'Loại ảnh': 'Kind of picture',
    'Lúc stack đã dùng flat': 'Flats were used for the stack',
    'Đang chụp gì?': 'What did you shoot?',
    'Tên dự án': 'Project name',
    'Mở dự án đó': 'Open that project',
    'Kích thước pixel': 'Pixel size',
    'Tiêu cự': 'Focal length',
    'Thêm ảnh đã stack để ghép…': 'Add stacked images to combine…',
    'Chỉ tạo, chưa chạy': "Create only, don't run",
    'Dùng lượt này': 'Use this set',
    'Tạo và chạy': 'Create and run',
    'Chỗ lấy ảnh gần đây': 'Recent photo folders',
    'Làm thành': 'Make',
    'Nền trời giữ nguyên.': 'The sky is left as it is.',
    'App tự san nền và bù tối góc.': 'The app flattens the sky and corrects the dark corners.',
    # importing.py
    'Không có ảnh thô nên mở ảnh đã stack. ': 'No raw frames, so the stacked image was opened. ',
    'Không thấy ảnh ở đây': 'No photos found here',
    'Không có ảnh RAW, FITS, TIF, Dwarf hay Seestar.': 'No RAW, FITS, TIF, Dwarf or Seestar photos here.',
    'Số tấm': 'Frames',
    'Để trống cũng được.': 'Optional.',
    ' Hơi ngắn, nên chụp thêm.': ' A bit short, shoot more next time.',
    'Không thấy ảnh trong {name}': 'No photos found in {name}',
    ' File không ghi tiêu cự hoặc cỡ pixel. Điền ở Chi tiết thì định vị sao nhanh hơn.':
        ' No focal length or pixel size in the file. Fill them in under Details for faster solving.',
    '{n} ảnh, video {s} giây.': '{n} photos, {s} s of video.',
    '{n} ảnh thì vệt còn ngắn.': '{n} photos make short trails.',
    'Nối {n} ảnh theo giờ chụp.': '{n} photos joined by capture time.',
    ',': '.',
    'không ghi thời gian phơi': 'exposure time not recorded',
    'Ảnh không ghi tiêu cự. Điền vào ô Tiêu cự.': 'No focal length in the photos. Enter it under Focal length.',
    ' và ': ' and ',
    # project.py
    'Mở chỗ khác…': 'Open elsewhere…',
    'Xoá…': 'Delete…',
    'Tất cả dự án': 'All projects',
    'Chưa có dự án. Kéo ảnh vào cửa sổ để bắt đầu.': 'No projects yet. Drop photos on the window to start.',
    'không đọc được': 'cannot be read',
    'Mở dự án ngoài {place}': 'Open a project outside {place}',
    '"{name}" không phải dự án Astro Studio. Chọn trong bảng dưới đây.': '"{name}" is not an Astro Studio project. Choose one in the table below.',
    'Đang xoá file tạm của "{name}"…': 'Deleting the temporary files of "{name}"…',
    'Chưa có ảnh xem trước.': 'No preview yet.',
    'Chưa xoá được file tạm của "{name}", chương trình khác đang mở.': 'Temporary files of "{name}" not deleted, another program has them open.',
    'Còn sót file tạm của "{name}": {m}': 'Some temporary files of "{name}" are left: {m}',
    'Đang chạy {name}. Xong mới mở được dự án khác.': 'Running {name}. You can open another project once it is done.',
    'Đã chọn {name}': '{name} selected',
    'Đã xoá file tạm của "{name}".': 'Deleted the temporary files of "{name}".',
    'Đã xoá file tạm của "{name}", ảnh đã xuất vẫn còn.': 'Deleted the temporary files of "{name}". The exported pictures are still there.',
    # howmany.py
    'Ghép bao nhiêu tấm': 'How many images to stack',
    'Các tấm sẽ ghép': 'Images to stack',
    'Lấy đoạn nào trong lượt chụp': 'Which part of the set to use',
    '{n} tấm liền nhau': '{n} images in a row',
    'Cả lượt, {n} tấm': 'The whole set, {n} images',
    'Tự chọn, {n} tấm': 'My own choice, {n} images',
    'Xem danh sách': 'Show the images',
    'Chụp từ {a} đến {b}': 'Taken from {a} to {b}',
    'Tấm {a} đến {b}': 'Frames {a} to {b}',
    'Càng nhiều tấm trời càng mịn, nhưng chỗ trời giáp đất càng nhoè.': 'More frames give a smoother sky but a blurrier edge along the ground.',
    'Đang soi từng tấm: {n} / {m}…': 'Checking frames: {n} / {m}…',
    '{n} trong {m} tấm nên xem lại, app chưa bỏ tấm nào.': '{n} of {m} frames need a look. None were removed.',
    'Đã soi hết, không thấy tấm lỗi.': 'All checked, no bad frames.',
    'Máy bị lệch từ {name}. Nên ghép riêng phần trước hoặc phần sau.': 'The camera moved at {name}. Stack only the frames before or after it.',
    # moved.py
    'Máy bị lệch từ {name}. Vệt sao sẽ gãy ở đó.': 'The camera moved at {name}. The trails will break there.',
    'Máy bị lệch từ {name}. Video sẽ giật ở đó.': 'The camera moved at {name}. The video will jump there.',
    'Chỉ lấy {n} tấm trước đó': 'Use only the {n} before it',
    'Chỉ lấy {n} tấm sau đó': 'Use only the {n} after it',
    'Chỉ lấy {n} tấm ở giữa': 'Use only the {n} in between',
    'Đang xem máy có bị lệch không: {n} / {m}…': 'Checking if the camera moved: {n} / {m}…',
    # calib.py
    'Dark và flat': 'Darks and flats',
    'Thêm dark': 'Add darks',
    'Thêm flat': 'Add flats',
    'không dùng': 'not used',
    'không dùng: {why}': 'not used: {why}',
    'khác máy ({cam})': 'another camera ({cam})',
    'khác giờ phơi hoặc ISO': 'another exposure or ISO',
    'Không dùng': 'Leave out',
    'Chọn thư mục {role}': 'Choose the {role} folder',
    'Chọn ảnh {role}': 'Choose the {role} images',
    'Ảnh RAW, FITS': 'RAW and FITS images',
    'Đang đọc {role}…': 'Reading the {role} images…',
    'Không thấy ảnh RAW hay FITS.': 'No RAW or FITS photos found.',
    'Đây là ảnh đang chọn để ghép, không dùng làm {role} được.': 'These are the photos being stacked, they cannot be used as {role}.',
    # framegrid.py
    'Máy lệch từ tấm này': 'Camera moved here',
    'File hỏng': 'Broken file',
    'Ánh sáng lạ': 'Stray light',
    'Ít sao, có thể do mây': 'Few stars, perhaps clouds',
    'Sao to, có thể mất nét': 'Large stars, perhaps out of focus',
    'Sao kéo dài, có thể bị rung': 'Drawn-out stars, perhaps shaken',
    'Khác thông số': 'Other settings',
    'Dùng tấm này': 'Use this image',
    'Danh sách ảnh': 'List of images',
    'Tất cả': 'All',
    'Tất cả {n}': 'All {n}',
    'Đang dùng': 'In use',
    'Đang dùng {n}': 'In use {n}',
    'Nên xem lại': 'Worth a look',
    'Nên xem lại {n}': 'Worth a look {n}',
    'Hiển thị': 'View',
    'Xếp theo giờ chụp': 'Sort by time taken',
    'Xếp theo tên': 'Sort by name',
    'Xếp theo thông số': 'Sort by camera settings',
    'Ảnh nhỏ': 'Small pictures',
    'Ảnh vừa': 'Medium pictures',
    'Ảnh lớn': 'Large pictures',
    'Làm sáng để dễ xem': 'Brighten to see more',
    'Lưới': 'Grid',
    'Một ảnh': 'One image',
    'Về ảnh đang tô': 'Back to painting',
    'Số tấm muốn lấy': 'How many images to use',
    'tấm': 'images',
    'Lấy từ tấm đang chọn': 'Start at this one',
    'Lấy các tấm chụp liền nhau, từ tấm đang chọn': 'Take frames in a row, from the selected one',
    'Chọn nhanh': 'Quick select',
    'Dùng hết': 'Use all',
    'Bỏ hết': 'Use none',
    'Dùng các tấm đang bôi đen': 'Use the selected images',
    'Bỏ các tấm đang bôi đen': 'Leave out the selected images',
    'Không thấy tấm lỗi.': 'No bad frames.',
    'App đang soi từng tấm…': 'The app is checking every image…',
    'Chưa chọn tấm nào.': 'No image chosen yet.',
    'Cần ít nhất {n} tấm để ghép.': 'At least {n} images are needed for a stack.',
    'Tổng phơi {t}': 'Total exposure {t}',
    'Bỏ {n} tấm nên xem lại': 'Leave out the {n} worth a look',
    # start.py
    'Khác máy thì không ghép chung được, chọn một lượt.': 'Photos from different cameras cannot be stacked together. Choose one set.',
    'Chọn một lượt. Muốn ghép vài lượt thì giữ Ctrl.': 'Choose one set. Hold Ctrl to combine several.',
    'Loại ảnh': 'Kind of photo',
    'Có {what}, xem cuối trang': '{what} found, see the end of the page',
    'Dark, flat trong thư mục này': 'Darks and flats in this folder',
    'Dùng cho các lượt cùng máy. Dark app tự nhận thì phải cùng giờ phơi và ISO.':
        'Used for sets from the same camera. Darks the app found must match exposure and ISO.',
    'Đã đọc {n} ảnh, đang tách lượt chụp…': '{n} photos read, sorting them into sets…',
    'Đây là': 'These are',
    'Chọn lượt khác': 'Choose another set',
    'Không còn lượt Light nào': 'No Light sets left',
    'Đổi một nhóm bên dưới thành Light.': 'Change a group below to Light.',
    'tự nhận vì ảnh đen': 'found because it is black',
    '{a} đến {b}': '{a} to {b}',
    'Khác máy hoặc khác tiêu cự, không ghép chung được.': 'Another camera or focal length cannot be stacked together.',
    'Đang chọn {k} lượt, {n} ảnh {cam}.': 'Selected: {k} sets, {n} photos, {cam}.',
    'Kèm {what}.': 'With {what}.',
    'Dark trong thư mục khác giờ phơi hoặc ISO nên không dùng.': 'The darks in this folder have another exposure or ISO and are not used.',
    'Ghép {k} lượt này': 'Stack these {k} sets',
    'Để riêng {n} ảnh lẻ, lấy lại ở Chi tiết.': '{n} odd photos set aside. Get them back under Details.',
    'Thư mục này có ảnh của {n} máy': 'This folder has photos from {n} cameras',
    'Thư mục này có {n} lượt chụp': 'This folder has {n} sets of photos',
    'Đang chọn {n} ảnh {cam}{at}.': 'Selected: {n} photos, {cam}{at}.',
    'Bỏ qua {n} ảnh lẻ, {m} ảnh đã stack.': '{n} single photos and {m} stacked images skipped.',
    'Bỏ qua {n} ảnh lẻ.': '{n} single photos skipped.',
    'Bỏ qua {m} ảnh đã stack.': '{m} stacked images skipped.',
    'Hoặc ghép chung cả {n} ảnh': 'Or stack all {n} photos together',
    '{d} lúc {t}': '{d} at {t}',
    '1/{n} giây mỗi tấm': '1/{n} s each',
    '{s:g} giây mỗi tấm': '{s:g} s each',
    '{a:g} đến {b:g} giây mỗi tấm': '{a:g} to {b:g} s each',
    'khoảng {m} phút mỗi tấm': 'about {m} min each',
    'Chọn ảnh': 'Choose photos',
    'Ảnh đọc được ({p0});;RAW máy ảnh ({p3});;FITS ({p1});;TIFF ({p2})': 'Photos the app reads ({p0});;Camera RAW ({p3});;FITS ({p1});;TIFF ({p2})',
    'Chưa đọc được JPG': 'JPG cannot be read yet',
    'Chưa đọc được ảnh này': 'Could not read this photo',
    '{n} ảnh {goal}': '{n} photos, {goal}',
    '{n} ảnh đã stack': '{n} stacked images',
    'Ảnh đã stack từ {n} khung': 'Stacked image of {n} frames',
    'Một tấm RAW': 'One RAW frame',
    'Ghép theo vị trí sao.': 'Combined by star position.',
    'Dwarf 3, {n} phiên': 'Dwarf 3, {n} sessions',
    'Ảnh TIF, đã có màu sẵn': 'TIF photos, already in colour',
    'Ảnh JPG hoặc TIF': 'JPG or TIF photos',
    'Bỏ qua {n} ảnh đã stack.': '{n} stacked images skipped.',
    'Có dark và flat.': 'Darks and flats found.',
    'Có dark, không có flat. App tự bù tối góc.': 'Darks, no flats. The app corrects the dark corners.',
    'Có flat, không có dark. App tự xoá điểm nóng.': 'Flats, no darks. The app removes hot pixels.',
    'Không có dark, flat. App tự xoá điểm nóng và bù tối góc.': 'No darks or flats. The app removes hot pixels and corrects the dark corners.',
    'Không có flat, tối góc xử lý ở bước San nền.': 'No flats, Flatten sky handles the dark corners.',
    'Cả lượt, {n} tấm chụp liền nhau': 'The whole set, {n} frames taken in a row',
    'Chỉ {n} tấm đã chọn': 'Only the {n} chosen frames',
    'App tự nhận': 'Detected by the app',
    'Đã đổi tay': 'Changed by you',
    'Ảnh này đã stack. {goal} cần các tấm gốc.': 'This is already stacked. {goal} needs the original frames.',
    '{goal} cần nhiều tấm, đang chỉ có một.': '{goal} needs several frames, there is only one.',
    'Ảnh chưa stack. Mục này cần FITS hoặc TIF đã ghép.': 'Not stacked yet. This needs a stacked FITS or TIF.',
    'Vệt sao cần ảnh RAW, bộ này là TIF.': 'Star trails need RAW photos, and these are TIF.',
    '{goal} cần RAW, FITS hoặc TIF. JPG chỉ làm được timelapse.': '{goal} needs RAW, FITS or TIF. JPG only works for timelapse.',
    '{goal} cần RAW của máy ảnh, bộ này chụp bằng {scope}.': '{goal} needs camera RAW files, these are from {scope}.',
    'Chưa đặt tên dự án.': 'Give the project a name.',
    'Tên không dùng được dấu {signs}': 'The name cannot contain {signs}',
    'Đã có dự án tên này.': 'There is a project with this name.',
    'Đã có {name}, app thêm số vào sau.': '{name} exists, so a number is added.',
    'Lưu trong {place}': 'Saved in {place}',
    'Mở hoặc tạo dự án trước': 'Open or create a project first',
    'Tạo dự án này trước': 'Create this project first',
    'Chờ AI tô xong…': 'Waiting for the AI…',
    'Đang chạy {name}. Xong mới chạy tiếp được.': 'Running {name}. You can go on once it is done.',
    'Khoảng {t}\nCần trống {gb} GB': 'About {t}\nNeeds {gb} GB free',
    'Không phải ghép lại': 'No restacking needed',
    'Ổ {disk} còn {free} GB, cần khoảng {gb} GB.': 'Drive {disk} has {free} GB left, about {gb} GB needed.',
    # projectlist.py
    'chỉ còn file xuất': 'exported files only',
    'lỗi ở bước {n}': 'failed at step {n}',
    'xong {n}/{m} bước': '{n}/{m} steps done',
    'Xoá "{name}"?': 'Delete "{name}"?',
    'Xoá file tạm, giữ file xuất': 'Delete temporary files, keep exports',
    'Trống ngay {gb}. Muốn chỉnh tiếp phải chạy lại từ ảnh gốc.': 'Frees {gb} now. To edit again you must run from the original photos.',
    'Không còn file tạm.': 'No temporary files left.',
    'Xoá toàn bộ': 'Delete everything',
    '{gb} vào Thùng rác, kể cả ảnh đã xuất. Dọn Thùng rác thì ổ mới trống thêm.':
        '{gb} goes to the Recycle Bin, exported pictures too. Empty the bin to free the space.',
    'Ảnh gốc vẫn giữ.': 'The original photos stay.',
    # compare.py
    'So với một tấm gốc. Giữ phím \\ để chỉ xem tấm đó': 'Compare with one original frame. Hold \\ to see only that frame',
    # runbar.py
    'Đang mở ảnh gốc…': 'Opening a photo…',
    'Ảnh gốc: {f}': 'Original photo: {f}',
    'Tiến độ dự án': 'Project progress',
    'Xong cả {n} bước': 'All {n} steps done',
    'Đang chạy {name}, {n} %': 'Running {name}, {n}%',
    'còn khoảng {m} phút': 'about {m} min left',
    'còn chừng một phút': 'about a minute left',
    'Bước {k} trên {n}': 'Step {k} of {n}',
    '{step}: tấm {k} / {n}': '{step}: frame {k} / {n}',
    '{step}: {what}': '{step}: {what}',
    'Đang làm: {step}': 'Now: {step}',
}


ENGINE = {
    'định vị theo sao mờ, {p0} sao': 'solved with faint stars, {p0} stars',
    '   ghi lên ảnh JPG: {p0} tên vật thể': '   written on the JPG: {p0} object names',
    ', có thanh thông tin': ', with an info bar',
    '{p0} tấm': '{p0} frames',
    'không có ảnh nào để ghép': 'there are no images to stack',
    'ảnh quá ít sao để canh các tấm với nhau': 'too few stars to align the images with each other',
    '   app ghép {p0} ảnh; bỏ {p1:.1f} % số đo lạc; ảnh mờ nhất có sao to gấp {p2:.2f} lần ảnh nét nhất':
        '   {p0} images stacked by the app; {p1:.1f} % stray readings dropped; stars in the softest image are {p2:.2f} times as wide as in the sharpest',
    '{p0} khác cỡ ảnh với dark hoặc bias': '{p0} is not the same size as the dark or bias',
    '{p0} khác cỡ ảnh với flat': '{p0} is not the same size as the flat',
    '   {p0} sao dùng để cân màu: đỏ x{p1:.3f}, lam x{p2:.3f} so với lục (sai số {p3:.3f}, {p4:.3f})':
        '   {p0} stars used for the color: red x{p1:.3f}, blue x{p2:.3f} against green (error {p3:.3f}, {p4:.3f})',
    '   ! mất tệp vùng đã sửa {p0}, dùng vùng app tìm':
        '   ! the file of your edited region is missing ({p0}); the region found by the app is used',
    '   ! chỉ định vị được gần đúng ({p0} sao, sai số {p1:.1f} px)':
        '   ! only roughly located ({p0} stars, error {p1:.1f} px)',
    '   dự án cũ dùng GraXpert: nay gỡ nền bằng cách của Astro Studio':
        "   this older project used GraXpert: the gradient is now removed by Astro Studio's own method",
    'không định vị được chính xác ảnh này: quá ít sao khớp danh mục':
        'this image could not be located exactly: too few stars match the catalog',
    '   {p0}: canh sao được {p1}/{p2} ảnh, dùng {p3}': '   {p0}: {p1}/{p2} images aligned on the stars, {p3} used',
    '   ! {p0} stack không canh được theo sao nên không ghép vào':
        '   ! {p0} stacks could not be aligned on the stars and are left out',
    '   định vị chính xác: {p0} sao, sai số {p1:.2f} px, có đo độ méo ống kính':
        '   located exactly: {p0} stars, error {p1:.2f} px, lens distortion measured',
    '   định vị chính xác: {p0} sao, sai số {p1:.2f} px': '   located exactly: {p0} stars, error {p1:.2f} px',
    '   ảnh bị lật như soi gương: app lật lại cho đúng bầu trời':
        '   the image is mirrored: the app flips it to match the sky',
    '{p0}: không canh được tấm nào theo sao': '{p0}: no image could be aligned on the stars',
    '   mặt đất: app lấy trung bình {p0} ảnh': '   land: {p0} images averaged by the app',
    '   canh sao được {p0}/{p1} ảnh, dùng {p2}': '   {p0}/{p1} images aligned on the stars, {p2} used',
    '   thêm {p0} tệp lớp cho Photoshop': '   {p0} more files, layers for Photoshop',
    '   độ nét các tấm đều nhau, sao rộng khoảng {p0:.1f} điểm ảnh':
        '   the photos are equally sharp, stars about {p0:.1f} pixels wide',
    '   ! {p0} tấm bị mềm, sao to hơn các tấm khác: ': '   ! {p0} soft photos, stars larger than in the others: ',
    '{p0} ({p1:.1f} lần)': '{p0} ({p1:.1f}×)',
    'dự án này ghép bằng cách cũ, không xuất được từng lớp':
        'this project was joined the old way, its layers cannot be exported',
    'không còn các tấm đã căn. Mở trang Chạy, chạy lại từ bước căn pano rồi xuất':
        'the aligned photos are gone. Open the Run page, run again from the alignment step, then export',
    'ổ đĩa còn {p0:.0f} GB, các lớp cần khoảng {p1:.0f} GB. Dọn bớt, chọn thư mục khác hoặc giảm cỡ ảnh pano':
        '{p0:.0f} GB left on the disk, the layers need about {p1:.0f} GB. Free some space, choose another folder or make the panorama smaller',
    'không đọc được vùng Giữ / Bỏ đã tô trên {p0}: thiếu tệp {p1}':
        'the Keep / Drop marks painted on {p0} could not be read: file {p1} is missing',
    '{p0} lớn hơn 4 GB, tệp TIF không chứa nổi. Giảm cỡ ảnh pano':
        '{p0} is larger than 4 GB, more than a TIF file can hold. Make the panorama smaller',
    'xuất trời và tiền cảnh': 'exporting sky and foreground',
    'xuất từng tấm {p0}/{p1}': 'exporting single photos {p0}/{p1}',
    'chỉ dự án pano mới xuất được từng lớp': 'only panorama projects can export layers',
    'không còn ảnh pano đã dựng. Mở trang Kiểm tra khung, bấm Dựng ảnh rồi xuất':
        'the built panorama is gone. Open the Check frames page, click Build image, then export',
    '   {p0} ảnh đã xong, giờ xuất các lớp cho Photoshop': '   {p0} pictures done, now the layers for Photoshop',
    'khung pano đã đổi so với ảnh hoàn thiện. Chạy lại rồi xuất':
        'the panorama frame changed after the picture was finished. Run again, then export',
    '   vùng Giữ / Bỏ trên {p0} tấm, bỏ hẳn {p1} tấm': '   Keep / Drop marks on {p0} photos, {p1} photos left out',
    '   ! không đo được độ nét các tấm: {p0}': '   ! the sharpness of the photos could not be measured: {p0}',
    'cân màu giữa các tấm': 'matching colour between photos',
    '   cân màu giữa các tấm: chỗ hai tấm chồng nhau lệch {p0} %, sau khi cân còn {p1} %':
        '   colour between photos: where two overlap they differ by {p0} %, after matching {p1} %',
    '   màu của hãng: cân trắng lúc chụp R x{p0}, B x{p1} và ma trận màu của máy':
        "   maker's colors: white balance as shot R x{p0}, B x{p1} and the camera's color matrix",
    '   màu: giữ nguyên màu có sẵn trong file, app không cân lại':
        '   colors: those already in the file are kept, the app does not balance them again',
    '   ! không đọc được cân trắng hoặc ma trận màu của máy trong file RAW: giữ nguyên màu cảm biến':
        "   ! the camera's white balance or color matrix could not be read from the RAW file: sensor colors kept",
    '   bỏ {p0} đèn đứng yên khỏi phép căn sao': '   left {p0} lights that stand still out of the star alignment',
    'không đọc được vùng đất đã tô: tô lại ở trang Kiểm tra khung':
        'the painted land could not be read: paint it again on the Check frames page',
    'vùng đất đã tô không khớp khung ảnh: tô lại ở trang Kiểm tra khung':
        'the painted land does not fit the frame: paint it again on the Check frames page',
    'vùng đất đã tô phủ gần hết ảnh: xoá bớt ở trang Kiểm tra khung':
        'the painted land covers almost the whole picture: erase some of it on the Check frames page',
    'lấy vùng đất đã tô': 'taking the painted land',
    'cân màu theo sao': 'white balance on the stars',
    '   máy tự trừ mức đen: nhiễu {p0:.1f} bị máy cắt ở 0, tính lại ánh sáng vùng tối theo đó':
        '   the camera takes its black level off itself: noise {p0:.1f} was cut off at 0, the light of the dark parts is worked out again',
    'ghép ảnh': 'stacking',
    'mở ảnh gốc': 'opening the frames',
    'hiệu chỉnh từng ảnh': 'calibrating each frame',
    'ghép mặt đất': 'stacking the land',
    'tìm sao': 'finding stars',
    'xếp các ảnh chồng khít theo sao': 'laying the frames on each other by the stars',
    'ảnh mờ nhất có sao to gấp {p0:.2f} lần ảnh nét nhất': 'stars in the softest frame are {p0:.2f} times as wide as in the sharpest',
    '   cân màu trời theo {p0} sao: R x{p1}, B x{p2}': '   sky white balance on {p0} stars: R x{p1}, B x{p2}',
    '   ! chỉ đo được {p0} sao trong file RAW: trời giữ cân trắng máy ghi lúc chụp':
        '   ! only {p0} stars could be measured in the RAW files: the sky keeps the white balance as shot',
    '   ! màu sao lệch quá xa cân trắng lúc chụp: trời giữ cân trắng máy ghi':
        '   ! the star colors are too far from the white balance as shot: the sky keeps the balance as shot',
    '   máy đã đổi kính lọc (dư đỏ): đất cũng lấy màu ban ngày đo theo sao, không theo cân trắng máy ghi':
        '   camera with its filter changed (too much red): the land also takes the daylight balance measured on the stars',
    '   cân màu đất riêng: đất không ngả lục hay hồng': '   land balanced on its own: no green or pink cast',
    '   cân màu đất riêng: bớt ngả lục, G x{p0}': '   land balanced on its own: less green, G x{p0}',
    '   cân màu đất riêng: bớt ngả hồng, G x{p0}': '   land balanced on its own: less pink, G x{p0}',
    '   ! không so được độ sáng bản stack với tấm RAW: lấy điểm sáng nhất làm mức cháy sáng':
        '   ! the brightness of the stack could not be compared with the RAW frame: its brightest point counts as burnt',
    '   có flat mà không có dark, bias: flat chỉ bù phần ánh sáng trên mức đen {p0} của máy':
        '   flats but no darks or bias: the flat only evens out the light above the camera\'s black level of {p0}',
    '   ánh sáng giữ đúng như file RAW: trừ mức đen {p0} của máy, cháy sáng ở {p1}':
        '   light kept as in the RAW file: black level {p0} of the camera taken off, burnt at {p1}',
    '   độ sáng: đúng như tấm RAW lúc chụp, mức cháy sáng của cảm biến nằm ở {p0} trong bản stack':
        '   brightness: as in the RAW frame, a burnt pixel of the sensor lies at {p0} in the stack',
    '   màu vệt sao: lấy đúng số đo của cảm biến, bỏ phần đỏ và lam mà bước giải màu thêm vào sao nhỏ':
        '   trail colours: as the sensor measured them, without the red and blue that debayering adds to small stars',
    '   gỡ tối góc: ống kính làm góc tối nhất còn {p0} % sáng so với giữa, bù đều cả ba kênh màu':
        '   dark corners taken off: the lens left the darkest corner {p0} % as bright as the middle, all three color channels raised alike',
    '   giữ đất theo vùng đã tô: {p0} % ảnh': '   land kept as painted: {p0} % of the picture',
    '   không tô đất: cả ảnh là trời, ghép theo sao': '   no land painted: the whole picture is sky and follows the stars',
    'card đồ hoạ': 'graphics card',
    'đã đo, chạy bằng {p0}': 'measured, runs on the {p0}',
    '   tự dò vị trí: chỉ thấy {p0} sao, không đủ': '   blind solve: only {p0} stars found, not enough',
    '   tự dò vị trí: ': '   blind solve: ',
    'tiêu cự / kích thước pixel đã cho không khớp hình sao, ':
        'the given focal length / pixel size does not fit the star pattern, ',
    'chưa biết tiêu cự, ': 'focal length unknown, ',
    'thử lần lượt các cỡ khung': 'trying one field size after another',
    ' quanh đối tượng đã nhập': ' around the given object',
    ' trên cả bầu trời': ' over the whole sky',
    '   tự dò vị trí trong {p0:.0f} giây: ': '   blind solve in {p0:.0f} s: ',
    'RA {p0:.2f}°, Dec {p1:+.2f}° ({p2}/{p3} sao sáng khớp, khung rộng {p4:.1f}°)':
        'RA {p0:.2f}°, Dec {p1:+.2f}° ({p2}/{p3} bright stars match, field {p4:.1f}° wide)',
    'không tìm ra (thấy {p0} sao tròn, {p1} đốm sáng)': 'not found ({p0} round stars, {p1} bright spots seen)',
    'Light (ảnh chính)': 'Light (main frames)',
    'Bỏ qua': 'Skip',
    '   ảnh chụp {p0}: đã xoay cho đứng như lúc cầm máy': '   picture taken {p0}: turned the way the camera was held',
    'dọc': 'upright',
    'ngược': 'upside down',
    '   ảnh đã được chuyển màu sẵn (có hồ sơ màu): giữ nguyên màu':
        '   the picture already has converted colors (it has a color profile): colors kept',
    '   màu thật: áp ma trận màu của ': '   true colors: applying the color matrix of ',
    'máy ảnh': 'the camera',
    '   màu thật: không rõ máy nào chụp, dùng ma trận màu trung bình của nhiều máy':
        '   true colors: camera unknown, using an average color matrix of many cameras',
    'Không tạo được thư mục {folder}: {p1}': 'Could not create the folder {folder}: {p1}',
    'Ổ đĩa không đủ chỗ: cần {p0}, đang trống {p1}. Dọn bớt rồi tải tiếp, phần đã tải vẫn giữ.':
        'Not enough disk space: {p0} needed, {p1} free. Free some space and continue; what was downloaded is kept.',
    'Tệp trên máy chủ khác với tệp app đang chờ. Cần bản app mới hơn.':
        'The file on the server differs from the one the app expects. A newer version of the app is needed.',
    'Máy chủ không cho tải tệp này (mã {p0}). Thử lại sau.': 'The server refused the download (code {p0}). Try again later.',
    'mã {p0}': 'code {p0}',
    'Ổ đĩa đầy. Dọn bớt rồi tải tiếp, phần đã tải vẫn giữ.':
        'The disk is full. Free some space and continue; what was downloaded is kept.',
    'Mất kết nối tới máy chủ ({last}). Kiểm tra mạng rồi bấm tải tiếp, phần đã tải vẫn giữ.':
        'Lost the connection to the server ({last}). Check the network and click continue; what was downloaded is kept.',
    'Tệp tải về bị hỏng nên app đã bỏ đi. Bấm tải lại.':
        'The downloaded file was damaged, so the app removed it. Click download again.',
    'Ổ đĩa đầy khi giải nén. Dọn bớt rồi tải tiếp, phần đã tải vẫn giữ.':
        'The disk filled up while unpacking. Free some space and continue; what was downloaded is kept.',
    'không thấy phần trời nào đủ rộng trong ảnh': 'no large enough part of sky was found in the image',
    '   mức: trời x{f_sky:.2f}, dải x{f_band:.2f}, sao x{f_star:.2f}; {p3}':
        '   levels: sky x{f_sky:.2f}, band x{f_band:.2f}, stars x{f_star:.2f}; {p3}',
    'không định vị được, tìm dải theo độ sáng': 'could not be located, looking for the band by brightness',
    'theo định vị sao': 'from the plate solve',
    '   {p0} hướng chụp khác nhau: định vị từng hướng': '   {p0} different directions: locating each one',
    '   mosaic {W}x{H} px quá lớn cho các bước sau: thu còn {p2:.0f}x{p3:.0f} px':
        '   mosaic {W}x{H} px is too large for the next steps: reduced to {p2:.0f}x{p3:.0f} px',
    '   mosaic {W}x{H} px, {scale:.2f}"/px, màu và độ sáng theo {p3}':
        '   mosaic {W}x{H} px, {scale:.2f}"/px, color and brightness follow {p3}',
    'chỉnh vị trí theo {p0} sao Gaia, sai số {p1:.2f} còn {p2:.2f} px':
        'position refined with {p0} Gaia stars, error {p1:.2f} down to {p2:.2f} px',
    'không đủ sao Gaia để chỉnh thêm vị trí': 'not enough Gaia stars to refine the position',
    '   ! {name}: phần chồng quá nhỏ, bỏ ra ngoài': '   ! {name}: the overlap is too small, left out',
    '   {name}: chồng {p1:.0f} %, sao lệch {p2:.2f} px ({p3} sao), hệ số màu {p4}':
        '   {name}: overlap {p1:.0f} %, stars differ by {p2:.2f} px ({p3} stars), color factors {p4}',
    '   cân nền {p0} ảnh cùng lúc: chỗ chồng còn lệch {p1:.2f} lần nhiễu':
        '   background of {p0} images leveled together: overlaps still differ by {p1:.2f} times the noise',
    '   cắt viền trống: còn {p0}x{p1} px, giữ {p2:.0f} % vùng trời đã chụp':
        '   empty edges cropped: {p0}x{p1} px left, keeping {p2:.0f} % of the captured sky',
    '   Ha theo hình tinh vân đã vẽ: ảnh khớp {p1:.0f} %': '   Ha by the drawing of nebulae: the picture agrees {p1:.0f} %',
    '   hình tinh vân đã vẽ: bỏ qua ({e})': '   drawing of nebulae: skipped ({e})',
    '{p1}: không đọc được': '{p1}: cannot be read',
    '   mức trời {s0:.4f}; {p1}; khí hydro (Ha) phủ {p2:.3f} % bầu trời':
        '   sky level {s0:.4f}; {p1}; hydrogen gas (Ha) covers {p2:.3f} % of the sky',
    'dải Ngân Hà theo định vị sao': 'Milky Way from the plate solve',
    'dải Ngân Hà theo độ sáng': 'Milky Way by brightness',
    'không đọc được {path}': 'could not read {path}',
    '   tối góc của ống kính: góc ảnh còn {p0:.0f} % độ sáng; các tấm lệch nhau {p1:.0f} %, sau khi cân còn {p2:.1f} %':
        '   lens vignetting: corners at {p0:.0f} % brightness; frames differ by {p1:.0f} %, {p2:.1f} % after leveling',
    '   ! quá ít sao để cân trắng: giữ màu gốc của máy': "   ! too few stars for white balance: keeping the camera's colors",
    '   cân trắng theo {p0} sao: R x{p1:.2f}, B x{p2:.2f}': '   white balance from {p0} stars: R x{p1:.2f}, B x{p2:.2f}',
    '   ống kính chung cho cả bộ: tâm quang học lệch ({p0:+.0f}, {p1:+.0f}) điểm ảnh; sao còn lệch {p2:.2f} điểm ảnh, 95 % dưới {p3:.2f}':
        '   one lens model for the whole set: optical center off by ({p0:+.0f}, {p1:+.0f}) pixels; stars still differ by {p2:.2f} pixels, 95 % under {p3:.2f}',
    'không định vị được sao trong bộ ảnh pano này: cần ít nhất hai tấm có trời sao rõ':
        'the stars in this panorama set could not be located: at least two frames with a clear starry sky are needed',
    '   {p0}/{p1} tấm tự định vị được; {n_sweeps} lượt xoay': '   {p0}/{p1} frames located on their own; {n_sweeps} sweeps',
    '   {p0}: định vị theo tấm bên cạnh, {p1} sao': '   {p0}: located from the neighboring frame, {p1} stars',
    '   {p0}: ! không định vị được, bỏ tấm này': '   {p0}: ! could not be located, frame left out',
    '   lượt {p0}: trục xoay Dec {p1:+.1f}°': '   sweep {p0}: rotation axis Dec {p1:+.1f}°',
    'không thấy bước xoay nào giữa các tấm: đây có phải bộ ảnh pano không?':
        'no turning between the frames was found: is this a panorama set?',
    'không có phần ảnh nào nằm trong khung đã chọn': 'no part of the image lies in the chosen frame',
    '!! Dự án này đang chạy ở cửa sổ khác. Chờ nó xong rồi chạy lại.':
        '!! This project is running in another window. Wait for it to finish, then run again.',
    '   ảnh đã ghép -> {f}': '   combined image -> {f}',
    '   ! chưa xuất ảnh đã ghép: {p0}': '   ! combined image not exported: {p0}',
    'Thư mục này không có file FITS đã stack. Chọn thẳng file ảnh.':
        'This folder has no stacked FITS file. Choose the image file itself.',
    '{p0}: chỉ mở được ảnh FITS, TIFF hoặc RAW máy ảnh.': '{p0}: only FITS, TIFF or camera RAW images can be opened.',
    '{p0}: không đọc được ảnh trong file này.': '{p0}: the image in this file could not be read.',
    'dự án này mở từ một ảnh có sẵn, không có bước ghép':
        'this project was opened from an existing image, it has no combining step',
    'chưa có ảnh ghép, hoặc tệp trung gian đã bị xoá': 'there is no combined image yet, or the intermediate file was deleted',
    'ổ đĩa còn ít chỗ (cần khoảng {p0:.1f} GB)': 'not enough disk space (about {p0:.1f} GB needed)',
    '{p0}: chỉ mở được FITS, TIFF hoặc RAW máy ảnh': '{p0}: only FITS, TIFF or camera RAW can be opened',
    '   ! stack đất {p0}x{p1} lệch cỡ stack {W}x{H}: bỏ qua':
        '   ! land stack {p0}x{p1} differs in size from the stack {W}x{H}: skipped',
    '   ! không định vị được sao: {e}': '   ! the stars could not be located: {e}',
    '   app vẫn chạy tiếp: bước cân màu sẽ dựa vào các sao trong ảnh, không cần vị trí':
        '   the app carries on: color calibration will use the stars in the image, no position needed',
    '   ảnh không ghi toạ độ và chưa có tên đối tượng: app tự dò vị trí trên trời':
        '   the image has no coordinates and no object name was given: the app searches the sky by itself',
    'app không tự dò ra ảnh chụp vùng trời nào: ảnh có thể quá ít sao, hoặc sao bị kéo vệt dài':
        'the app could not find which part of the sky this is: the image may have too few stars, or the stars are trailed',
    '   ! ảnh không chụp {p0}: tâm ảnh cách đó {off:.0f}°. App dùng vị trí dò được':
        '   ! the image does not show {p0}: its center is {off:.0f}° away. The app uses the position it found',
    'toạ độ đã cho': 'the given position',
    '   tiêu cự theo hình sao: {p0:g} mm': '   focal length from the star pattern: {p0:g} mm',
    ' (quy về cảm biến full-frame)': ' (as on a full-frame sensor)',
    'máy này chưa có danh mục sao Gaia. Tải ở trang Dự án của app rồi định vị lại':
        "this computer has no Gaia star catalog yet. Download it on the app's Project page, then solve again",
    '   ! tự dò vị trí: {e}': '   ! blind solve: {e}',
    '   ảnh chưa định vị được: cân màu theo các sao trong ảnh, không dùng danh mục':
        '   the image is not located yet: calibrating color from the stars in the image, without a catalog',
    '   ! máy chưa có dữ liệu phổ sao (SPCC) cho vùng trời này: cân màu bằng màu sao (PCC)':
        '   ! no star spectra (SPCC) on this computer for this part of the sky: calibrating with star colors (PCC)',
    '   ! cân màu theo phổ sao (SPCC) không chạy được, thử màu sao (PCC): {e}':
        '   ! calibration from star spectra (SPCC) could not run, trying star colors (PCC): {e}',
    '   ! cân màu theo danh mục không chạy được: {e}': '   ! calibration from a catalog could not run: {e}',
    '   app cân màu theo các sao trong ảnh': '   the app calibrates color from the stars in the image',
    'tách sao': 'star removal',
    '   khử nhiễu {p0:.1f} s; nhiễu theo cỡ (độ sáng): ': '   denoised in {p0:.1f} s; noise by size (brightness): ',
    '   làm nét: quá ít sao để đo, bỏ qua': '   sharpening: too few stars to measure, skipped',
    '   làm nét {p0:.1f} s; cỡ sao đo được {p1:.1f} đến {p2:.1f} px, {p3} ô': '   sharpened in {p0:.1f} s; stars measure {p1:.1f} to {p2:.1f} px, {p3} blocks',
    '   làm nét tinh vân {p0:.1f} s': '   nebula sharpened in {p0:.1f} s',
    '   ! dự án cũ: khử nhiễu, làm nét, tách sao nay làm bằng cách của Astro Studio, ảnh sẽ khác bản trước đôi chút':
        '   ! older project: denoising, sharpening and star removal are now done the Astro Studio way, the image will differ slightly from before',
    '   xem {p0} ảnh chụp mấy ô trời': '   checking how many fields of sky {p0} frames show',
    '   ! {p0} ảnh chụp vùng trời khác, không chạm mosaic ({p1}…): bỏ qua':
        '   ! {p0} frames show another part of the sky, not touching the mosaic ({p1}…): skipped',
    '   ! {p0} ảnh ít sao, không rõ thuộc ô nào: bỏ qua ({p1}{p2})':
        '   ! {p0} frames with few stars, unclear which field they belong to: skipped ({p1}{p2})',
    '   mọi ảnh chụp cùng một ô trời: stack như thường': '   all frames show the same field: stacking as usual',
    '   {p0} ô: ': '   {p0} fields: ',
    ' ảnh': ' frames',
    '   -- ô {j}/{p1}: {p2} ảnh': '   -- field {j}/{p1}: {p2} frames',
    ' mẻ {i}': ' batch {i}',
    'Ô {j}': 'Field {j}',
    'không thấy ảnh light nào': 'no light frames found',
    'mọi ảnh light đều bị bỏ: giữ lại ít nhất một ảnh': 'all light frames are left out: keep at least one',
    '   bỏ {p0} ảnh theo lựa chọn, còn {p1}': '   {p0} frames left out as chosen, {p1} remain',
    '   ! {p0} ảnh có ánh sáng lạ, nên xem ở trang Kiểm tra khung: {p1}{p2}':
        '   ! {p0} frames have unusual light in them, see the Check frames page: {p1}{p2}',
    'không tạo được master {kind}': 'could not create the master {kind}',
    'ảnh {kind} của {name} (ví dụ {p0}) có cỡ khung khác các ảnh còn lại nên không ghép chung được. Bỏ các ảnh đó ra ở trang Nhập ảnh rồi chạy lại':
        '{kind} frames from the {name} (such as {p0}) have another frame size than the rest, so they cannot be stacked together. Take them out on the Import page and run again',
    'ảnh TIF chỉ stack được với dark, flat, bias cũng là TIF': 'TIF frames can only be stacked with darks, flats and bias that are TIF too',
    '   {p0} ảnh TIF đã có màu sẵn: stack thẳng, không debayer': '   {p0} TIF frames already in colour: stacked as they are, no debayering',
    '   ! không tách được đất trước khi căn sao': '   ! the land could not be separated before star alignment',
    '   đất che {p0:.0f} % khung khi đo phép căn sao (đèn dưới đất không bị tưởng là sao)':
        '   land covers {p0:.0f} % of the frame while star alignment is measured (so lamps on the ground are not taken for stars)',
    '   ! mẻ {j}: chỉ canh sao được {got}/{p2} ảnh': '   ! batch {j}: only {got}/{p2} frames could be aligned',
    'mẻ {j} chỉ canh sao được {p1}/{p2} ảnh. Dọn thêm chỗ trống trên ổ đĩa để ghép một mẻ, hoặc bỏ bớt ảnh mây, ảnh rung':
        'batch {j}: only {p1}/{p2} frames could be aligned. Free more disk space so everything fits in one batch, or leave out cloudy and shaken frames',
    'định vị dải Ngân Hà': 'locating the Milky Way',
    '   định vị được theo {p0} sao, góc nhìn ngang {p1:.0f}°': '   located with {p0} stars, horizontal field of view {p1:.0f}°',
    '   ! quá ít trời để gỡ tối góc: bỏ qua': '   ! too little sky to remove vignetting: skipped',
    '   gỡ tối góc và ô nhiễm: góc trên còn {p0:.0f} % sáng so với giữa':
        "   vignetting and light pollution removed: upper corners at {p0:.0f} % of the center's brightness",
    'ảnh đen trắng: kiểu Dải Ngân Hà cần ảnh màu': 'black and white image: the Milky Way type needs a color image',
    '   ! stack đất {p0}x{p1} lệch cỡ ảnh: bỏ qua': '   ! land stack {p0}x{p1} differs in size from the image: skipped',
    '   cắt viền stack: trên {t}, dưới {b}, trái {l}, phải {r} điểm ảnh':
        '   stack edges cropped: top {t}, bottom {b}, left {l}, right {r} pixels',
    '   ! không định vị được ({p0} sao): app tìm dải Ngân Hà theo độ sáng':
        '   ! could not be located ({p0} stars): the app finds the Milky Way by brightness',
    'tìm đường chân trời': 'finding the horizon',
    '   thử định vị lại, chỉ dùng phần trời': '   locating again, with the sky only',
    '   cắt viền ít ảnh chồng: trên {t}, dưới {b}, trái {l}, phải {r} điểm ảnh':
        '   borders with fewer frames cut off: top {t}, bottom {b}, left {l}, right {r} px',
    'dựng trời sau cây': 'building the sky behind the trees',
    '   máy đứng yên trên chân: đất trôi {drift} điểm ảnh trong khung từ tấm đầu tới tấm cuối, sao trên trời đi {way}':
        '   the camera stood on a tripod: the land moved {drift} pixels in the frame from the first photo to the last, the stars {way}',
    '   máy đặt trên tracker: đất trôi {drift} điểm ảnh trong khung từ tấm đầu tới tấm cuối, sao trên trời đi {way}':
        '   the camera was on a star tracker: the land moved {drift} pixels in the frame from the first photo to the last, the stars {way}',
    '   đất và cây lấy từ {file}, tấm nét nhất': '   land and trees come from {file}, the sharpest photo',
    '   trời sau cây dựng từ {n} ảnh; đất và cành che {p} % ảnh': '   sky behind the trees built from {n} photos; land and branches cover {p} % of the picture',
    '   ! không đủ ảnh để dựng trời sau cây: ghép đất như trước': '   ! not enough photos to build the sky behind the trees: land put in the older way',
    '   ! không còn đủ ảnh gốc để dựng trời sau cây: ghép đất như trước': '   ! some of the photos are gone, so the sky behind the trees cannot be built: land put in the older way',
    '   ! không dựng được trời sau cây ({kind}: {e}): ghép đất như trước': '   ! the sky behind the trees could not be built ({kind}: {e}): land put in the older way',
    '   ! không định vị được sao nên không dựng được trời sau cây: ghép đất như trước': '   ! the stars were not recognised, so the sky behind the trees cannot be built: land put in the older way',
    '   đất lấy từ stack không căn sao (máy đứng yên): núi và cây giữ nét':
        '   land taken from the stack without star alignment (camera standing still): mountains and trees stay sharp',
    '   đất chiếm {p0:.0f} % ảnh; mép rõ ở {p1:.0f} % bề ngang':
        '   land takes up {p0:.0f} % of the image; clear edge over {p1:.0f} % of the width',
    '   đèn cháy đưa về trắng ấm: {p0:.2f} % ảnh': '   blown-out lamps turned warm white: {p0:.2f} % of the image',
    'ảnh {p0}x{p1}, ảnh không sao và mặt nạ trời lệch cỡ': 'image {p0}x{p1}, starless image and sky mask differ in size',
    'ổ đĩa còn {p0:.1f} GB trống, bước ghép pano cần khoảng {p1:.1f} GB':
        '{p0:.1f} GB free on the disk, stitching the panorama needs about {p1:.1f} GB',
    '{p0} khác cỡ ảnh với các tấm còn lại': '{p0} differs in size from the other frames',
    'đọc RAW {p0}/{p1}': 'reading RAW {p0}/{p1}',
    '   {p0} điểm nóng của cảm biến được xoá': '   {p0} hot pixels of the sensor removed',
    'pano cần ít nhất 3 tấm': 'a panorama needs at least 3 frames',
    'pano hiện chỉ nhận file RAW của máy ảnh': 'panoramas currently accept camera RAW files only',
    'file RAW không ghi tiêu cự: đặt tham số "focal" (mm) cho bước ghép pano':
        'the RAW file has no focal length: set the parameter "focal" (mm) of the stitching step',
    '   ! không biết mức đen của {p0}: tối góc có thể cân chưa hết':
        '   ! black level of {p0} unknown: vignetting may not be fully leveled',
    'máy này': 'this camera',
    '   {cam}: {p1} tấm, mức đen {black:g}': '   {cam}: {p1} frames, black level {black:g}',
    'định vị sao {k}/{n}': 'locating stars {k}/{n}',
    'cần ít nhất hai tấm phơi ngắn có sao để làm lớp trời':
        'at least two short exposures with stars are needed for the sky layer',
    '   {n_long} tấm phơi dài hơn: chỉ dùng cho mặt đất, vì sao trong đó đã thành vệt':
        '   {n_long} longer exposures: used for the land only, their stars are trailed',
    '   ! trục xoay các lượt lệch nhau {p0:.0f}°: chân trời chỉ là ước lượng, chỉnh bằng "Nghiêng chân trời" và "Cong chân trời" ở trang Kiểm tra khung nếu cần':
        '   ! rotation axes of the sweeps differ by {p0:.0f}°: the horizon is only an estimate, adjust "Tilt horizon" and "Curve horizon" on the Check frames page if needed',
    'trời + đất': 'sky + land',
    '   khung {p0}×{p1} ({p2:.0f} MP), {p3:.0f}° × {p4:.0f}°, {p5:.1f}′ mỗi điểm ảnh':
        '   frame {p0}×{p1} ({p2:.0f} MP), {p3:.0f}° × {p4:.0f}°, {p5:.1f}′ per pixel',
    'ghép tấm {k}/{n}': 'joining frame {k}/{n}',
    '   {p0}, khung {p1}×{p2} ({p3:.0f} MP), {p4:.1f}′ mỗi điểm ảnh ở giữa':
        '   {p0}, frame {p1}×{p2} ({p3:.0f} MP), {p4:.1f}′ per pixel in the middle',
    '   màu thật: áp ma trận màu của máy ảnh': "   true colors: applying the camera's color matrix",
    '   san nền trời: bớt loang màu và chênh sáng giữa các vùng trời':
        '   flattening the sky: evening out color blotches and brightness differences',
    'giữ hình dạng': 'keep shapes',
    'mắt cá mềm': 'soft fisheye',
    'toàn bầu trời': 'full sky',
    'trải phẳng': 'flat',
    'pano_finish cần kết quả của bước ghép pano': 'pano_finish needs the result of the stitching step',
    'ảnh {p0}x{p1} và mặt nạ trời {p2}x{p3} lệch cỡ': 'image {p0}x{p1} and sky mask {p2}x{p3} differ in size',
    '   ! {name}: không định vị được nên không ghép vào ({p1})':
        '   ! {name}: could not be located, so it is not combined ({p1})',
    '   ! {name}: không có toạ độ sao nên không ghép vào': '   ! {name}: no star coordinates, so it is not combined',
    'không định vị sao được cho ảnh nào: thiếu toạ độ, tiêu cự hoặc cỡ pixel':
        'no image could be located: coordinates, focal length or pixel size are missing',
    '   ! không định vị được ô nào nên không ghép được mosaic: dùng ô có nhiều ảnh nhất':
        '   ! no field could be located, so no mosaic can be made: using the field with the most frames',
    '   các ảnh chụp cùng một vùng trời: gộp theo ảnh mốc':
        '   the images show the same part of the sky: combined on the reference image',
    '   ! {p0}: vùng trời không chạm các ô còn lại nên không ghép vào':
        '   ! {p0}: does not touch the other fields, so it is not joined',
    '   mosaic: {p0} ô từ {p1} ảnh stack': '   mosaic: {p0} fields from {p1} stacks',
    'không định vị sao được cho {p0}: thiếu toạ độ, tiêu cự hoặc cỡ pixel':
        '{p0} could not be located: coordinates, focal length or pixel size are missing',
    'khung ghép quá lớn ({W}x{H} px): chọn tỉ lệ pixel thô hơn':
        'the combined frame is too large ({W}x{H} px): choose a coarser pixel scale',
    '   cân màu theo {p0} sao trong ảnh: R {p1:.3f}, G {p2:.3f}, B {p3:.3f}':
        '   color from {p0} stars in the image: R {p1:.3f}, G {p2:.3f}, B {p3:.3f}',
    '   ! chỉ có {p0} sao đo được màu: chỉ cân nền trời về xám':
        '   ! only {p0} stars with a measurable color: only the sky background is balanced to gray',
    '{label}, ước tính': '{label}, estimated',
    '{p0} ghép tấm {k}/{n}': '{p0} joining frame {k}/{n}',
    'làm nét': 'sharpening',
    'khử nhiễu': 'denoising',
    'ghép vệt sao cần ít nhất 5 tấm chụp liên tục':
        'star trails need at least 5 frames shot in a row',
    'ghép vệt sao hiện chỉ nhận file RAW của máy ảnh':
        'star trails take camera RAW files only for now',
    '   {cam}: {n} tấm trong {minutes:.0f} phút, vệt dài khoảng {p3:.1f}°; máy nghỉ khoảng {pause:.1f} giây giữa hai tấm':
        '   {cam}: {n} frames in {minutes:.0f} minutes, trails about {p3:.1f}° long; the camera paused about {pause:.1f} s between frames',
    '   ! máy nghỉ lâu giữa hai tấm nên vệt có thể bị đứt: lần sau tắt khử nhiễu phơi sáng lâu trong máy':
        '   ! long pauses between frames can break the trails: next time turn off long-exposure noise reduction in the camera',
    '   ! {p0} chỗ máy ngừng chụp lâu hơn (lâu nhất {p1:.0f} giây): vệt có khoảng hở ở đó':
        '   ! the camera stopped for longer in {p0} places (at most {p1:.0f} s): the trails have gaps there',
    '   ! các tấm có thời gian phơi khác nhau: vệt có thể sáng tối không đều':
        '   ! the frames have different exposure times: trails may vary in brightness',
    'tìm tấm bị đèn rọi {i}/{m}':
        'looking for frames with a lamp {i}/{m}',
    '   {some} tấm có đèn rọi vào cảnh: chỉ bỏ phần bị sáng, phần còn lại vẫn dùng':
        '   {some} frames have a lamp shining into the scene: only the lit part is left out, the rest is used',
    'ghép vệt sao {seen}/{n}':
        'joining star trails {seen}/{n}',
    'nối vệt sao':
        'closing the trails',
    'ghi ảnh':
        'writing images',
    '   xoá {p0} vệt máy bay, vệ tinh ở {p1} tấm':
        '   removed {p0} aircraft or satellite trails in {p1} frames',
    '   {p0} điểm nóng, điểm chết của cảm biến được xoá':
        '   removed {p0} hot or dead pixels of the sensor',
    '   ! quá ít sao để tìm đường chân trời: coi cả ảnh là trời':
        '   ! too few stars to find the skyline: the whole picture counts as sky',
    '   {p0} sao đang di chuyển, nhanh nhất {speed:.1f} điểm ảnh mỗi tấm':
        '   {p0} moving stars, the fastest {speed:.1f} pixels per frame',
    '   đất chiếm {p0:.0f} % ảnh':
        '   land takes {p0:.0f} % of the picture',
    '   ! ảnh được xếp loại flat trông như ảnh chụp cảnh: không dùng':
        '   ! the frames marked as flats look like pictures of a scene: not used',
    '   mặt đất: không đọc được màu máy ảnh, dùng chung cân trắng với trời':
        "   land: the camera's colours could not be read, same white balance as the sky",
    '   cân trắng mặt đất theo màu máy ảnh: R x{p0:.2f}, G x{p1:.2f}, B x{p2:.2f}':
        "   land white balance from the camera's colours: R x{p0:.2f}, G x{p1:.2f}, B x{p2:.2f}",
    '   ít sao quá, không đo được độ lệch màu của ống kính':
        '   too few stars to measure the colour offset of the lens',
    '   ống kính vẽ lệch màu: đỏ {p0:.2f}, lam {p1:.2f} điểm ảnh so với lục ({p2} sao)':
        '   the lens shifts colours: red {p0:.2f}, blue {p1:.2f} pixels from green ({p2} stars)',
    '   màu nền trời: đỏ/lục từ {p0:.2f} đến {p1:.2f} qua khung hình, đưa về xám đều':
        '   sky colour: red/green from {p0:.2f} to {p1:.2f} across the frame, evened to grey',
    '; không cần chỉnh':
        '; no correction needed',
    '{n} sao, lệch {s:.2f}':
        '{n} stars, off by {s:.2f}',
    'không khớp':
        'no match',
    '   ! chỉ {p0}/{p1} ảnh khớp sao theo cách bù méo ống kính: dùng cách căn thường':
        '   ! only {p0}/{p1} frames matched with lens distortion corrected: using the usual alignment',
    '   căn sao có bù méo ống kính: {p0}/{p1} ảnh khớp; ':
        '   stars aligned with lens distortion corrected: {p0}/{p1} frames matched; ',
    '   một độ méo ống kính chung cho mọi ảnh: {p0}/{p1} ảnh khớp thêm sao ở rìa, ảnh lệch nhất từ {p2} lên {p3} sao':
        '   one lens distortion for all photos: {p0}/{p1} frames now meet more stars at the edges, the worst one went from {p2} to {p3} stars',
    '   xoá {p0} điểm nóng đứng yên trên nền trời':
        '   removed {p0} hot pixels standing still in the sky',
    'bỏ {p0}':
        'left out {p0}',
    'ảnh đầu {p0} điểm ảnh, ảnh cuối {p1}':
        'first frame {p0} pixels, last frame {p1}',
    'mẻ {j} có quá ít ảnh khớp sao. Bỏ bớt ảnh mây, ảnh rung rồi chạy lại':
        'part {j} has too few frames whose stars match. Leave out cloudy or shaken frames and run again',
    '   dựng lại ảnh mặt đất từ {p0} ảnh khớp sao':
        '   land stacked again from the {p0} frames whose stars match',
    '   ! không thấy thư mục hiệu chuẩn {calib}: chạy không dùng dark, flat, bias':
        '   ! calibration folder {calib} not found: running without darks, flats and bias',
    '   ! không có thư mục hiệu chuẩn (CALI_FRAME): chạy không dùng dark, flat, bias':
        '   ! no calibration folder (CALI_FRAME): running without darks, flats and bias',
    '   ! thiếu ảnh bias trong CALI_FRAME: bỏ qua bias':
        '   ! no bias frame in CALI_FRAME: going on without bias',
    '   ! thiếu ảnh bias: dùng flat ir_{ir} chưa trừ bias':
        '   ! no bias frame: flat ir_{ir} is used without subtracting bias',
    '   ! thiếu ảnh flat ir_{ir}: bỏ qua flat cho bộ lọc này':
        '   ! no flat ir_{ir}: going on without a flat for this filter',
    'các ảnh stack không chồng lên nhau nên không ghép được':
        'the stacks do not overlap, so they cannot be combined',
    'không có vùng ảnh hợp lệ đủ lớn để ghép':
        'no valid area large enough to combine',
    'chưa chọn định dạng tệp nào để xuất':
        'no output file format selected',
    '   ! tệp đã có trong thư mục đích, đổi tên thành {base} để không ghi đè':
        '   ! file already exists in destination folder, renamed to {base} to avoid overwriting',
    'Thông tin bản mới không đúng chữ ký của tác giả nên app bỏ qua.':
        'The update information does not carry the author\'s signature, so the app ignores it.',
    'Không đọc được thông tin bản mới. Thử lại sau.':
        'The update information could not be read. Try again later.',
    'Không hỏi được studio.skyradar.vn. Kiểm tra mạng rồi thử lại.':
        'Could not reach studio.skyradar.vn. Check the internet connection and try again.',
    'Tệp cài đã tải không còn nguyên vẹn nên app đã bỏ đi. Bấm tải lại.':
        'The downloaded setup file is no longer intact, so the app removed it. Download it again.',
    'không ghi được tệp {dst}':
        'could not write file {dst}',
    # timelapse & video
    'chưa tìm thấy FFmpeg để xuất video MP4: cài FFmpeg hoặc chỉ đường dẫn trong cấu hình công cụ':
        'FFmpeg was not found for MP4 video export: install FFmpeg or set its path in the tool config',
    'FFmpeg dừng bất ngờ: {p0}':
        'FFmpeg stopped unexpectedly: {p0}',
    'không thay được {name} vì tệp đang mở ở chương trình khác. Video mới nằm ở {part}':
        'could not replace {name} because another program has it open. The new video is in {part}',
    'FFmpeg xuất video thất bại (mã {code}): {p1}':
        'FFmpeg video export failed (code {code}): {p1}',
    'không ghi được proxy {path}':
        'could not write proxy {path}',
    'không đọc được proxy {path}':
        'could not read proxy {path}',
    'không đọc được ảnh {p0}':
        'could not read image {p0}',
    'không ghi được {path}':
        'could not write {path}',
    'ảnh không ghi giờ chụp nên không tính được đường đi của sao':
        'the pictures have no capture time, so the path of the stars cannot be worked out',
    'ảnh không ghi tiêu cự ống kính nên không định vị được sao':
        'the pictures do not say the focal length, so the stars cannot be plate-solved',
    'không nhận ra sao trong bộ ảnh này':
        'no star pattern was recognized in this set',
    'lõi Ngân Hà không nằm trong khung hình của bộ ảnh này':
        'the Milky Way core is outside the frame of this set',
    '   máy ảnh bị dịch ở khung {where}: khung hình bám theo vị trí mới':
        '   the camera was moved at frame {where}: the picture follows from its new position',
    '   bỏ đèn rọi vào cảnh: {p0}/{p1} khung':
        '   lamps lighting the scene removed: {p0}/{p1} frames',
    '   bỏ khung sương trùm: {p0}/{n} khung':
        '   fogged-in frames left out: {p0}/{n}',
    '   {p0} ảnh lệch khung nhau: cân nền từng ảnh, nhạt dần ở mép':
        '   {p0} frames cover different parts: each sky levelled, fading towards the edges',
    '   ! flat quá tối, chỉ {p0:.1f} % dải sáng của máy: góc ảnh dễ lệch sáng và loang màu. Lần sau chụp flat sáng khoảng một nửa':
        '   ! the flats are too dark, only {p0:.1f} % of the range of the camera: corners may come out uneven and colored. Next time expose the flats to about half',
    '   nền còn lệch: sáng {light:.1f} %, màu {colour:.1f} %': '   sky still uneven: light {light:.1f} %, color {colour:.1f} %',
    '   giữ bụi: nền sáng được gỡ sau khi tách sao':
        '   keep dust: the background is taken off once the stars are out',
    '   ! ảnh có quá ít nền để đo: giữ nguyên nền':
        '   ! too little sky in this picture to measure: the background stays',
    '   giữ bụi: nền chênh {p0:.0f} %, giữa ảnh là vật thể {p1:.0f} %':
        '   keep dust: the sky varied by {p0:.0f} %, the middle counts as an object by {p1:.0f} %',
    '   bỏ khung bằng tay: {by_hand}/{n} khung':
        '   frames taken out by hand: {by_hand}/{n}',
    '   bám lõi Ngân Hà: định vị {p0} khung theo sao, lõi nằm trong ảnh ở {p1}/{n} khung':
        '   following the Milky Way core: {p0} frames plate-solved, the core is in the picture in {p1}/{n} frames',
    '   ! không chỉnh riêng được Dải Ngân Hà: {p0}': '   ! the Milky Way cannot be adjusted on its own: {p0}',
    '   Dải Ngân Hà: đo trên {p0} khung tối nhất': '   Milky Way: measured on the {p0} darkest frames',
    'Dải Ngân Hà không nằm trong khung hình của bộ ảnh này': 'the Milky Way is not in the picture in this set',
    'không tách được Dải Ngân Hà khỏi nền trời trong bộ ảnh này': 'the Milky Way cannot be told from the sky background in this set',
    '   ! không bám được lõi Ngân Hà: {p0}':
        '   ! cannot follow the Milky Way core: {p0}',
    '   bám lõi Ngân Hà{who}: định vị {p1} khung theo sao':
        '   following the Milky Way core{who}: {p1} frames plate-solved',
    '   ! không bám được lõi Ngân Hà{who}: {p1}':
        '   ! cannot follow the Milky Way core{who}: {p1}',
    'không mở được dự án timelapse để nối: {root}':
        'could not open the timelapse project to join: {root}',
    'dự án "{p0}" chưa chạy xong bước Hoàn thiện: mở dự án đó, chạy xong rồi nối lại':
        'project "{p0}" has not finished its Finish step: open it, run it, then join it again',
    '   nối {p0} đêm: {names}; chuyển cảnh {join} khung':
        '   joining {p0} nights: {names}; dissolve {join} frames',
    'timelapse cần ít nhất 5 ảnh chụp liên tục':
        'timelapse needs at least 5 continuous frames',
    '   ! bộ ảnh lẫn RAW và ảnh thường: chỉ dùng {p0} file RAW':
        '   ! mixed RAW and standard images: using {p0} RAW files only',
    '   {p0}: {n} tấm trong {minutes:.0f} phút, nghỉ khoảng {pause:.1f} giây giữa hai tấm':
        '   {p0}: {n} frames in {minutes:.0f} minutes, about {pause:.1f} s pause between frames',
    '   ! {p0} chỗ máy ngừng chụp lâu hơn (lâu nhất {p1:.0f} giây)':
        '   ! camera paused longer in {p0} places (longest {p1:.0f} s)',
    '   {p0}: {n} tấm, ảnh không ghi giờ chụp nên xếp theo tên file':
        '   {p0}: {n} frames without a capture time, so they are in the order of their file names',
    '   phát hiện thay đổi phơi sáng / ISO (Holy Grail): bật Khử bước nhảy ở trang Hoàn thiện để làm mượt':
        '   exposure / ISO changes detected (Holy Grail): raise Holy Grail leveling on the Finish page to smooth them',
    'đọc ảnh RAW {p0}/{n}':
        'reading RAW frame {p0}/{n}',
    'chuẩn hoá màu {p0}/{n}':
        'calibrating color {p0}/{n}',
    'đọc ảnh {p0}/{n}':
        'reading image {p0}/{n}',
    'đo độ sáng {p0}/{n}':
        'measuring brightness {p0}/{n}',
    'sẵn sàng':
        'ready',
    '   xuất video {out_w}×{out_h}, {fps} fps, {n} khung ({p3:.1f}s) -> {p4}':
        '   exporting video {out_w}×{out_h}, {fps} fps, {n} frames ({p3:.1f}s) -> {p4}',
    'xuất video {p0}/{n}, còn khoảng {p1} phút':
        'exporting video {p0}/{n}, about {p1} min left',
    'xuất video {p0}/{n}':
        'exporting video {p0}/{n}',
    '   ! mất tệp vùng chọn {p0}, vật này không được chỉnh riêng':
        '   ! the painted area {p0} is missing, this object is not adjusted',
    'không đọc được vùng chọn {p0}':
        'cannot read the painted area {p0}',
    '   {p0:.0f} % ảnh có sao đi qua':
        '   stars passed over {p0:.0f} % of the picture',
    '   đường chân trời: {p0}; đất chiếm {p1:.0f} % ảnh':
        '   horizon: {p0}; land covers {p1:.0f} % of the picture',
    '   ! AI không chạy được ({p0}), chỉ dựa vào vệt sao':
        '   ! the AI could not run ({p0}), going by the star trails alone',
    'AI tìm mép đất, vệt sao tìm vật che':
        'the AI finds the edge of the land, the star trails what stands in front of the sky',
    'theo vệt sao':
        'by the star trails',
    '{p0} là ảnh JPG. App cần ảnh RAW, FITS hoặc TIF. Muốn làm timelapse từ JPG thì kéo cả thư mục vào.':
        '{p0} is a JPG. The app needs RAW, FITS or TIF photos. To make a timelapse from JPGs, drop the whole folder.',
    '{p0}: app không đọc được loại file này. App cần ảnh RAW, FITS hoặc TIF.':
        '{p0}: the app cannot read this kind of file. It needs RAW, FITS or TIF photos.',
    'Không thấy {p0}. File hay thư mục này có thể đã bị đổi chỗ.': 'Cannot find {p0}. The file or folder may have been moved.',
    'Ghép ảnh TIF cần ít nhất 3 tấm. Muốn mở một ảnh đã ghép thì chọn đúng một tấm.':
        'Stacking TIF photos takes at least 3 of them. To open a stacked image, choose just that one.',
}
