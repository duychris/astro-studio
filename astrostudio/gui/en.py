"""English text of the window, by the Vietnamese it stands for (see i18n.py). Names in {braces} must stay as they are.
WINDOW: text in gui/*.py, looked up as written. ENGINE: what the engine writes to the log, errors and progress."""

WINDOW = {
    'Phiên bản {v}':
        'Version {v}',
    'Ghép ảnh':
        'Stacking',
    'Đo sao trong từng tấm, căn có bù méo ống kính, bỏ vệt máy bay, vệ tinh và số đo lạc. Tấm nào nét, ít nhiễu thì được tính nhiều hơn.':
        'Measures the stars in every photo, aligns with lens distortion taken into account, and leaves out aircraft, satellites and stray readings. Sharper, less noisy photos count for more.',
    'Dark, flat và giải màu':
        'Darks, flats and demosaicing',
    'Trừ dark, chia flat, vá điểm nóng, tính màu cho lưới Bayer và Fuji X-Trans.':
        'Subtracts darks, divides by flats, mends hot pixels, and works out color for Bayer and Fuji X-Trans sensors.',
    'Định vị và cân màu':
        'Plate solving and color',
    'Nhận ra vùng trời từ hình sao dù ảnh không ghi toạ độ, đo độ méo ống kính, rồi cân màu theo sao Gaia.':
        'Recognizes the field from its star pattern even when the file has no coordinates, measures the lens distortion, then balances color on Gaia stars.',
    'Gỡ nền, khử nhiễu, làm nét, tách sao':
        'Gradient removal, noise reduction, sharpening, star removal',
    'Tính từ chính ảnh của bạn, không dùng AI.':
        'Worked out from your own picture, without AI.',
    'Trời ghép theo sao, đất ghép riêng. Vùng dải lấy theo ánh sáng thật nên mép tan dần.':
        'The sky is stacked on the stars, the land on its own. The Milky Way area follows its real light, so its edge fades out.',
    'Pano và mosaic':
        'Panoramas and mosaics',
    'Đặt từng tấm vào đúng chỗ trên bầu trời rồi mới nối, ghép xong vẫn đổi được kiểu chiếu.':
        'Every photo is placed where it belongs in the sky before joining, and the projection can still be changed afterwards.',
    'Star trails và timelapse':
        'Star trails and timelapse',
    'Bảy kiểu vệt vẽ lại từ một lần ghép, khử nhấp nháy, cân chỗ đổi tốc độ và ISO.':
        'Seven trail styles redrawn from a single stack, deflicker, and evened-out changes of shutter speed and ISO.',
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
    'Từ bản 0.3.9 app tự làm mọi bước, từ file RAW tới ảnh cuối, không gọi phần mềm xử lý ảnh nào khác.':
        'Since version 0.3.9 the app does every step itself, from the RAW file to the final picture, without calling any other imaging program.',
    'Phần dùng của người khác':
        'Work by others',
    'Giấy phép và lời cảm ơn':
        'License and thanks',
    'Tới bản 0.3.8, phần ghép ảnh, định vị và cân màu chạy bằng {siril}. Cảm ơn nhóm Siril. Astro Studio là dự án độc lập, không phải sản phẩm của nhóm Siril.':
        'Up to version 0.3.8, stacking, plate solving and color ran on {siril}. Thank you to the Siril team. Astro Studio is an independent project, not a product of the Siril team.',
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
    'Sáng hoặc tối cả ảnh. Đơn vị EV: +1 là sáng gấp đôi': 'Brightens or darkens the whole image. In EV: +1 is twice as bright',
    'Kéo xa vùng sáng và vùng tối, lấy nền trời làm mốc':
        'Spreads bright and dark areas apart, with the sky background as the anchor',
    'Tương phản': 'Contrast',
    'Kéo trái để lấy lại chi tiết ở lõi quá sáng': 'Drag left to recover detail in an overly bright core',
    'Vùng sáng': 'Highlights',
    'Kéo phải để thấy phần mờ quanh tinh vân, thiên hà': 'Drag right to reveal the faint parts around nebulae and galaxies',
    'Vùng tối': 'Shadows',
    'Chỉ làm sáng tinh vân, thiên hà. Nền trời giữ nguyên':
        'Brightens only the nebula or galaxy. The sky background stays as it is',
    'Làm nổi đối tượng': 'Lift object',
    'Chỗ sáng nhất của ảnh': 'The brightest parts of the image',
    'Vùng trắng': 'Whites',
    'Chỗ tối nhất của ảnh. Kéo trái: đen sâu hơn': 'The darkest parts of the image. Drag left: deeper blacks',
    'Vùng đen': 'Blacks',
    'Kéo sáng vùng mờ': 'Stretch faint areas',
    'Mức kéo sáng ảnh gốc, làm trước mọi thanh khác. Càng cao càng thấy nhiều phần mờ, nhiễu cũng rõ hơn':
        'How far the original is stretched, before every other slider. Higher shows more of the faint parts, and more noise',
    'Nhiệt độ màu': 'Temperature',
    'Trái: xanh lạnh · Phải: vàng ấm': 'Left: cool blue · Right: warm yellow',
    'Cân lục – hồng': 'Tint',
    'Trái: ngả lục · Phải: ngả hồng': 'Left: greener · Right: pinker',
    'Tăng màu nhạt trước, màu đã đậm thì ít đổi': 'Boosts pale colors first and leaves strong colors mostly alone',
    'Độ tươi màu': 'Vibrance',
    'Tăng hoặc giảm đều mọi màu. Trái hết: ảnh đen trắng': 'Raises or lowers all colors equally. Far left: black and white',
    'Độ bão hoà': 'Saturation',
    'Ngả dải màu đang chọn sang màu bên cạnh': 'Shifts the selected color range toward its neighbor',
    'Sắc màu': 'Hue',
    'Chỉ dải màu đang chọn': 'Only the selected color range',
    'Độ sáng': 'Luminance',
    'Làm rõ dải bụi, nhánh xoắn bằng tương phản cục bộ': 'Brings out dust lanes and spiral arms with local contrast',
    'Độ nổi chi tiết': 'Clarity',
    'Giảm chói lõi': 'Tame bright core',
    'Nén vùng lõi sáng để thấy chi tiết bên trong': 'Compresses the bright core to show the detail inside',
    'Làm mịn vân lấm tấm ở tinh vân, thiên hà và nền. Sao giữ nguyên':
        'Smooths the grainy texture in nebulae, galaxies and the background. Stars stay as they are',
    'Độ mềm chi tiết': 'Detail softness',
    'Giữ nét mép': 'Keep edges',
    'Thấp: mềm cả vân khí · Cao: chỉ mịn chỗ mờ, mép và vân vẫn rõ':
        'Low: softens gas texture too · High: smooths only faint areas, edges and texture stay clear',
    'Ánh sáng đỏ của khí hydro. Trái hết: tắt hẳn · Phải hết: sáng gấp 3':
        'The red light of hydrogen gas. Far left: off · Far right: 3 times brighter',
    'Độ sáng Ha': 'Ha brightness',
    'Sắc đỏ Ha': 'Ha red tone',
    'Trái: đỏ cam · Phải: đỏ hồng': 'Left: orange red · Right: pinkish red',
    'Bụi, tinh vân phản xạ, thân thiên hà. Trái hết: tắt hẳn · Phải hết: sáng gấp đôi':
        'Dust, reflection nebulae, the body of a galaxy. Far left: off · Far right: twice as bright',
    'Độ sáng RGB': 'RGB brightness',
    'Màu của bụi, tinh vân phản xạ, thân thiên hà': 'The color of dust, reflection nebulae and the body of a galaxy',
    'Độ bão hoà RGB': 'RGB saturation',
    'Kéo phải nếu bụi hoặc lõi thiên hà bị tính nhầm là Ha. Dùng chung cho lớp Ha và lớp RGB':
        'Drag right if dust or a galaxy core is mistaken for Ha. Shared by the Ha and RGB layers',
    'Ngưỡng tách Ha': 'Ha threshold',
    'Chỉ nền trời. Trái: tối hơn · Phải: sáng hơn': 'Sky background only. Left: darker · Right: brighter',
    'Độ sáng nền': 'Background brightness',
    'Chỉ nền trời. Trái: xanh lạnh · 0: xám trung tính · Phải: vàng ấm':
        'Sky background only. Left: cool blue · 0: neutral gray · Right: warm yellow',
    'Màu nền': 'Background color',
    'Khử nhiễu nền': 'Background noise reduction',
    'Làm mịn nền trời. Đối tượng giữ nguyên': 'Smooths the sky background. The object stays as it is',
    '0: nền xám hẳn. Giảm khi nền loang màu': '0: fully gray background. Lower it when the background is blotchy',
    'Độ bão hoà nền': 'Background saturation',
    'Làm ngôi sao nhỏ lại': 'Makes the stars smaller',
    'Thu nhỏ sao': 'Star reduction',
    'Sao nhỏ': 'Small stars',
    'Độ sáng của các sao nhỏ. 0: bỏ hết · 100: giữ nguyên': 'Brightness of the small stars. 0: none · 100: unchanged',
    'Độ sáng của mọi ngôi sao. 100: giữ nguyên': 'Brightness of all stars. 100: unchanged',
    'Độ sáng sao': 'Star brightness',
    '0: sao trắng · 100: đúng màu đã cân': '0: white stars · 100: true calibrated color',
    'Độ bão hoà sao': 'Star saturation',
    'Càng cao càng thấy nhiều sao mờ': 'Higher shows more faint stars',
    'Kéo sáng sao mờ': 'Stretch faint stars',
    'Chi tiết': 'Detail',
    'Màu': 'Color',
    'Màu từng dải': 'Color mixer',
    'Ánh sáng': 'Light',
    'Tự động chỉnh nhóm {gname}': 'Adjust {gname} automatically',
    'Đo ảnh rồi đặt: {names}.\nCác thanh khác giữ nguyên. Ctrl+Z để trở lại.':
        'Measures the picture, then sets: {names}.\nThe other sliders stay. Ctrl+Z goes back.',
    'Đang đo ảnh…': 'Measuring the picture…',
    'Ảnh xem trước chưa mở xong. Chờ một chút rồi bấm lại.': 'The preview is still opening. Wait a moment, then press again.',
    'Không đo được ảnh: {p0}': 'Could not measure the picture: {p0}',
    'Bạn vừa kéo thanh trong lúc app đo. Bấm Tự động lần nữa.': 'A slider moved while the picture was being measured. Press Automatic again.',
    '{gname}: đã vừa, không cần chỉnh thêm.': '{gname}: already fine, nothing to change.',
    'Tự động: {names}. Ctrl+Z để trở lại.': 'Automatic: {names}. Ctrl+Z goes back.',
    'Ảnh': 'Image',
    'Tách Ha': 'Ha separation',
    'Nền': 'Sky',
    'Nền trời': 'Sky background',
    'Bầu trời': 'Sky area',
    'Đơn vị EV: +1 là sáng gấp đôi': 'In EV: +1 is twice as bright',
    'Độ sáng bầu trời': 'Sky brightness',
    'Làm nổi Dải Ngân Hà': 'Enhance Milky Way',
    'Tăng tương phản giữa dải sáng và các đám bụi tối': 'Raises the contrast between the bright band and the dark dust clouds',
    'Bớt ánh đèn đô thị và quầng sáng sát chân trời': 'Reduces city light and the glow near the horizon',
    'Giảm ô nhiễm ánh sáng': 'Reduce light pollution',
    'Màu bầu trời': 'Sky color',
    'Trái: xanh lạnh · 0: xám trung tính · Phải: vàng ấm': 'Left: cool blue · 0: neutral gray · Right: warm yellow',
    'Mặt đất': 'Land area',
    'Đơn vị EV: +1 là sáng gấp đôi, nhiễu cũng rõ hơn': 'In EV: +1 is twice as bright, and noise shows more',
    'Độ sáng mặt đất': 'Land brightness',
    'Cả ảnh': 'Whole image',
    'Kéo xa vùng sáng và vùng tối': 'Spreads bright and dark areas apart',
    'Kéo trái để lấy lại chi tiết ở chỗ quá sáng': 'Drag left to recover detail in overly bright spots',
    'Tăng hoặc giảm đều mọi màu': 'Raises or lowers all colors equally',
    '100: như kiểu ảnh · Phải: dải sáng và rõ hơn': '100: as in the style · Right: brighter, clearer band',
    '0: trời xám, không nhuộm · 100: đủ màu của kiểu ảnh': '0: gray sky, not tinted · 100: the full color of the style',
    'Độ đậm màu trời': 'Sky color strength',
    'Độ sáng của các sao nhỏ. 0: bỏ hết · 100: như kiểu ảnh': 'Brightness of the small stars. 0: none · 100: as in the style',
    'Độ sáng của mọi ngôi sao. 100: như kiểu ảnh': 'Brightness of all stars. 100: as in the style',
    'Màu máy ghi được, kéo sáng mềm: lõi kem, bụi nâu, tinh vân đỏ hồng nếu máy đã độ (astro mod).':
        'The colors the camera recorded, softly stretched: cream core, brown dust, pinkish red nebulae if the camera is astro-modified.',
    'Màu thật': 'True color',
    'Trời tối xám xanh, dải màu kem, đất tối.': 'Dark blue-gray sky, cream band, dark land.',
    'Xám đá': 'Slate',
    'Trời xanh sáng, dải hồng tím, đất xám.': 'Bright blue sky, pink-purple band, gray land.',
    'Đỉnh trời tối, chân trời ngả vàng và cam hồng, đất nâu.': 'Dark zenith, horizon turning yellow and orange pink, brown land.',
    'Ấm': 'Warm',
    'Cam – vàng': 'Orange – yellow',
    'Hồng – cam': 'Pink – orange',
    'Tất cả màu': 'All colors',
    'Lam ngọc': 'Cyan',
    'Lam – tím': 'Blue – purple',
    'Vàng – lục': 'Yellow – green',
    'Tím – hồng': 'Purple – pink',
    'Chỉ các màu {p0}. Trái hết: xám': 'Only the {p0} colors. Far left: gray',
    'Kéo phải: chỉ tăng màu ở chỗ sáng hơn nền, để nhiễu không bị nhuộm màu':
        'Drag right: boosts color only where it is brighter than the background, so noise is not tinted',
    'Ngân Hà': 'Milky Way',
    'Phải: dải sáng nổi khỏi nền trời · Trái hết: chìm vào nền':
        'Right: the band stands out from the sky · Far left: it sinks into the background',
    'Phải: rõ dải bụi tối và đám sao · Trái: mềm hơn': 'Right: clearer dark dust lanes and star clouds · Left: softer',
    'Mọi màu của dải. Trái hết: xám': 'All colors of the band. Far left: gray',
    'Bảo vệ nền': 'Protect background',
    'Ánh sáng đỏ của khí hydro. Trái hết: tắt hẳn · Phải hết: sáng gấp 6':
        'The red light of hydrogen gas. Far left: off · Far right: 6 times brighter',
    'Chỉ phần trời ngoài dải. Đơn vị EV: +1 là sáng gấp đôi': 'Only the sky outside the band. In EV: +1 is twice as bright',
    'Độ sáng nền trời': 'Sky background brightness',
    'Màu nền trời': 'Sky background color',
    'Trái: xanh lạnh · 0: như ảnh gốc · Phải: vàng ấm': 'Left: cool blue · 0: as in the original · Right: warm yellow',
    'Mọi màu của nền. Kéo trái khi nền loang màu': 'All colors of the background. Drag left when the background is blotchy',
    'Bớt quầng sáng đô thị trên trời, nhất là sát chân trời': 'Reduces city glow in the sky, most of all near the horizon',
    'Khử nhiễu nền trời': 'Sky noise reduction',
    'Gỡ nền': 'Background extraction',
    'Trừ ánh đèn đô thị và mảng màu loang khỏi nền trời. Dải Ngân Hà, sao và vùng đất đã tô giữ nguyên':
        'Takes city light and patches of color off the sky background. The Milky Way, the stars and the painted land stay as they are',
    'Mức gỡ nền': 'Extraction amount',
    '100: nền đều hẳn · Kéo trái: giữ lại một phần': '100: an even background · Left: keeps part of it',
    'Ảnh có quá ít trời trống nên không gỡ nền được.': 'There is too little open sky in this picture to extract the background.',
    'Làm mịn nền trời. Dải Ngân Hà và sao giữ nguyên': 'Smooths the sky background. The Milky Way and the stars stay as they are',
    'Trái hết: sao trắng': 'Far left: white stars',
    'Kéo phải để thấy chi tiết ở núi và cây': 'Drag right to show detail in mountains and trees',
    'Kéo trái để dịu đèn và mây sáng': 'Drag left to soften lamps and bright clouds',
    'Chỉ mặt đất. Trái: xanh lạnh · Phải: vàng ấm': 'Land only. Left: cool blue · Right: warm yellow',
    'Mọi màu của mặt đất. Trái hết: xám': 'All colors of the land. Far left: gray',
    'Đất': 'Land',
    'Dải Ngân Hà có tiền cảnh': 'Milky Way with foreground',
    'mảng sáng lạ': 'unusual glow',
    'vạch sáng': 'bright streak',
    'đã bỏ': 'left out',
    'Ảnh nghi hỏng': 'Suspect frames',
    '{p0} ảnh nghi hỏng': 'Suspect frames: {p0}',
    'mở hoặc tạo dự án': 'open or create a project',
    'Chưa mở dự án': 'No project open',
    'Tiến độ tổng': 'Overall progress',
    'Dừng': 'Stop',
    'Dừng bước đang chạy (Shift+F5). Các bước đã xong vẫn giữ.': 'Stop the running step (Shift+F5). Finished steps are kept.',
    'Chạy tất cả': 'Run all',
    'Chạy mọi bước chưa xong (F5)': 'Run every step that is not finished (F5)',
    'Trước / sau': 'Before / after',
    'So sánh trước/sau (giữ phím \\ để xem riêng ảnh trước)': 'Compare before/after (hold \\ to see the before image alone)',
    'Tinh vân, thiên hà, cụm sao: nhiều ảnh thô chụp cùng một vùng trời': 'Nebulae, galaxies, clusters: many raw frames of one part of the sky',
    'Nhiều ảnh chụp liên tục, máy đứng yên một hướng': 'Many frames in a row from a camera that does not move',
    'Thư mục ảnh RAW chụp liên tục, máy đứng yên. App nối đường đi của các ngôi sao thành vệt dài.':
        'A folder of RAW frames taken in a row from a fixed camera. The app joins the paths of the stars into long trails.',
    'Chọn nơi lưu dự án': 'Choose where to save the project',
    'Chọn thư mục chứa dự án. App tạo một thư mục con mang tên dự án trong đó.':
        'Choose the folder that will hold the project. The app makes a subfolder with the project name in it.',
    'Cắt': 'Crop',
    'Kéo khung để cắt ảnh khi xuất. Ảnh gốc không bị cắt, lúc nào cũng mở rộng lại được.':
        'Drag a frame to crop the exported picture. The original is never cropped; you can widen the frame again at any time.',
    'Tỉ lệ khung cắt': 'Crop shape',
    'Tự do': 'Free',
    'Tỉ lệ gốc': 'Original shape',
    'Toàn ảnh': 'Whole',
    'Bỏ cắt: khung trùm hết ảnh': 'No crop: the frame covers the whole picture',
    'Áp dụng': 'Apply',
    'Vừa khung': 'Fit',
    'Tuyến tính': 'Linear',
    'Thang logarit: dễ thấy vùng mờ và sao yếu': 'Logarithmic scale: easier to see faint regions and dim stars',
    'Thang tuyến tính: đúng tỉ lệ số điểm ảnh': 'Linear scale: proportional to pixel counts',
    'Toạ độ và giá trị R G B (0–255) của ảnh xem trước 8 bit, không phải ảnh gốc.':
        'Coordinates and R G B values (0–255) of the 8-bit preview image, not the original file.',
    'Toạ độ và màu điểm ảnh dưới con trỏ': 'Cursor pixel coordinates and color',
    '{x}, {y} · R {r} G {g} B {b} (xem trước 8 bit)': '{x}, {y} · R {r} G {g} B {b} (8-bit preview)',
    'Bước tiếp theo': 'Next step',
    'Xoá dự án…': 'Delete project…',
    'Dọn tệp trung gian…': 'Free up space…',
    'Xoá ảnh của các bước giữa chừng để ổ đĩa trống thêm. Vẫn chỉnh và xuất ảnh được như thường.':
        'Deletes the pictures of the steps in between to free disk space. You can still adjust and export as usual.',
    'Dự án này đang chạy. Dừng hoặc chờ xong rồi mới dọn được.': 'This project is running. Stop it or wait until it is done, then free up space.',
    'Còn bước chưa chạy xong. Chạy hết rồi mới dọn được.': 'Some steps have not run yet. Run them all first, then free up space.',
    'Không còn tệp trung gian nào dọn được: các tệp còn lại đều cần để chỉnh và xuất ảnh.':
        'Nothing left to free up: the remaining files are all needed to adjust and export.',
    'Đã dọn {p0}.': 'Freed {p0}.',
    ' {n} tệp đang được chương trình khác mở nên vẫn còn.': ' {n} files stayed because another program has them open.',
    'Xoá hẳn {p0} tệp trung gian của dự án này?': 'Permanently delete {p0} of this project\'s intermediate files?',
    'Không lấy lại được từ Thùng rác.\n\nGiữ nguyên: ảnh gốc, ảnh đã ghép, ảnh đã xuất và mọi tệp cần để kéo thanh '
    'trượt rồi xuất ảnh.\n\nNếu sau này đổi một bước ở giữa (san nền, khử nhiễu, tách sao…), các bước từ sau '
    'khi ghép sẽ chạy lại. Không phải ghép lại từ ảnh thô.':
        'They do not go to the Recycle Bin.\n\nKept: your original frames, the stack, exported pictures and everything needed to move the '
        'sliders and export.\n\nIf you later change a step in between (background, noise reduction, star removal…), the steps after stacking '
        'run again. The raw frames are not stacked again.',
    'Dọn': 'Free up',
    'Xoá dự án': 'Delete project',
    'Mở dự án': 'Open project',
    'Huỷ': 'Cancel',
    'Chuyển dự án đang mở vào Thùng rác. Ảnh gốc không bị đụng tới.':
        'Move the open project to the Recycle Bin. The original frames are not touched.',
    'Xoá dự án "{name}"?': 'Delete the project "{name}"?',
    'Các thiết lập, chỉnh sửa và tệp trung gian ({p0}) chuyển vào Thùng rác của Windows. Muốn lấy lại thì khôi phục từ đó; '
    'dọn Thùng rác rồi ổ đĩa mới trống thêm.\n\nẢnh gốc đã nhập không bị đụng tới.':
        'Its settings, edits and working files ({p0}) go to the Windows Recycle Bin. Restore them from there if you want them back; '
        'disk space is freed once the bin is emptied.\n\nThe original frames are not touched.',
    'Dự án khác đang dùng ảnh trong dự án này và có thể không chạy lại được: {p0}':
        'Other projects use pictures in this one and may not run again: {p0}',
    'Giữ lại ảnh đã xuất ({n} tệp)': 'Keep the exported pictures ({n} files)',
    'Dự án này đang chạy. Dừng hoặc chờ xong rồi mới xoá được.': 'This project is running. Stop it or wait before deleting it.',
    'Không chuyển được vào Thùng rác: {p0}. Có thể chương trình khác đang mở tệp, hoặc ổ này không có '
    'Thùng rác. Phần còn lại vẫn giữ nguyên.':
        'Could not move to the Recycle Bin: {p0}. Another program may have a file open, or this drive has no '
        'Recycle Bin. The rest is still in place.',
    'Đã chuyển dự án "{name}" vào Thùng rác.': 'The project "{name}" is in the Recycle Bin.',
    ' Ảnh đã xuất còn ở {p0}': ' The exported pictures are still in {p0}',
    'Stack ảnh máy ảnh': 'Stack camera frames',
    'Về trang Chạy': 'Back to Run',
    'Xem các ảnh này': 'Look at them',
    '{n} ảnh có ánh sáng lạ, có thể để lại vạch hay mảng sáng trong ảnh cuối.':
        '{n} frames have stray light that may leave streaks or bright patches in the final picture.',
    'Sang bước tiếp theo (Alt+→)': 'Go to the next step (Alt+→)',
    'Tiếp: {p0}': 'Next: {p0}',
    'Đang chạy, xong thì sang được bước sau.': 'Running. You can go on when it is done.',
    'Chạy xong thì sang được bước sau.': 'You can go on once the run is done.',
    'Ctrl+1. Ở trang Hoàn thiện: xem ảnh gốc của lần xuất gần nhất':
        'Ctrl+1. On the Finish page: shows the latest export at full size',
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
    'Mỗi bước mất khoảng một phút với ảnh 24 MP. Tắt bước nào thì app bỏ qua bước đó và chạy lại các bước sau.':
        'Each step takes about a minute for a 24 MP image. Switch one off and the app skips it and runs the later steps again.',
    'Dự án cũ': 'Older project',
    'Dự án này khử nhiễu, làm nét hoặc tách sao bằng Cosmic Clarity, StarNet2. App không dùng hai công cụ đó nữa. Kết quả đã có vẫn dùng được; muốn làm lại bằng cách của Astro Studio thì bấm nút dưới, ảnh sẽ khác đi đôi chút. Ảnh đã xuất vẫn giữ.':
        'This project was denoised, sharpened or had its stars removed with Cosmic Clarity or StarNet2, which the app no longer uses. The results you have still work. To redo them the Astro Studio way, press the button below; the image will look slightly different. Exported images are kept.',
    'Giới thiệu {APP_NAME}': 'About {APP_NAME}',
    'Phần mềm miễn phí, mã nguồn mở theo giấy phép GPL-3.0 trở lên.':
        'Free, open-source software under the GPL-3.0 license or later.',
    'Mã nguồn và giấy phép của các phần đi kèm: {link}': 'Source code and licenses of the bundled parts: {link}',
    'Ủng hộ tác giả': 'Support the author',
    'Ủng hộ tác giả…': 'Support the author…',
    'Mời tác giả ly cà phê?': 'Buy the author a coffee?',
    'Astro Studio miễn phí và mở mã nguồn. Nếu app giúp bạn có thêm một tấm ảnh ưng ý, một ly cà phê sẽ giúp tác giả tỉnh táo làm tiếp vào những đêm mây mù.':
        'Astro Studio is free and open source. If it helped you get a photo you love, a coffee keeps the author awake to improve it on cloudy nights.',
    'Mã VietQR để chuyển khoản': 'VietQR code for a bank transfer',
    'Quét bằng app ngân hàng, số tiền tuỳ bạn.': 'In Vietnam: scan with your bank app, any amount.',
    'Chép': 'Copy',
    'Chép tài khoản nhận': 'Copy the account',
    'Đã chép': 'Copied',
    'Ủng hộ từ nước ngoài…': 'Donate online…',
    'Bao nhiêu cũng quý. Không ủng hộ cũng không sao, app vẫn đủ mọi tính năng.':
        'Any amount is appreciated. If not, no worries: every feature stays yours.',
    'Đóng': 'Close',
    'Mở dự án đã có, hoặc tạo dự án mới từ ảnh thô hay ảnh đã stack.':
        'Open an existing project, or create one from raw frames or a stacked image.',
    'Gần đây': 'Recent',
    'Chưa có dự án nào. Bấm "Dự án mới…" để bắt đầu.': 'No projects yet. Click "New project…" to start.',
    'Ảnh FITS hoặc TIFF đã stack sẵn (từ Siril, DSS, PixInsight…), hoặc một file RAW đơn của máy ảnh. App bỏ qua bước stack, bắt đầu từ gỡ nền. Chọn nhiều FITS, khác máy hay khác đêm cũng được, thì app ghép chúng theo vị trí sao. File gốc không bị sửa.':
        'A FITS or TIFF image that is already stacked (from Siril, DSS, PixInsight…), or a single camera RAW file. The app skips stacking and starts with gradient removal. Pick several FITS files, even from different cameras or nights, and the app combines them by star positions. Your original files are never changed.',
    'Thư mục ảnh RAW của máy ảnh. Thư mục con lights / darks / flats / bias được nhận tự động; app nhận sai thì đổi loại của nhóm đó. Dwarf 3, Seestar và ảnh TIF cũng dùng được.':
        'A folder of camera RAW files. Subfolders named lights / darks / flats / bias are recognized automatically; if the app gets one wrong, change the type of that group. Dwarf 3, Seestar and TIF files work too.',
    'Mở một ảnh (FITS, TIFF, RAW) hoặc ghép nhiều FITS': 'Open one image (FITS, TIFF, RAW) or combine several FITS',
    'Stack thư mục ảnh thô': 'Stack a folder of raw frames',
    'Chọn…': 'Browse…',
    'Quét': 'Scan',
    'Có ánh sáng lạ mà các ảnh chụp cạnh nó không có, ví dụ đèn rọi vào ống kính. Bấm vào một ảnh để xem, tích để bỏ khỏi stack.':
        'These have light in them that the neighboring frames do not, such as a lamp shining into the lens. Click a frame to view it, tick it to leave it out of the stack.',
    'Dùng cả khung Dwarf đánh dấu "failed" (app tự loại khung mờ)':
        'Also use frames Dwarf marked "failed" (the app drops blurred ones itself)',
    'Thêm ảnh để ghép…': 'Add images to combine…',
    'Ghép thêm ảnh đã stack từ máy, ống kính hay đêm chụp khác': 'Combine with stacked images from another camera, lens or night',
    'App định vị sao cho từng ảnh, đặt tất cả lên cùng một lưới pixel, rồi cân độ sáng và màu theo các ngôi sao chung. Máy, ống kính hay đêm chụp khác nhau đều được.':
        'The app locates the stars in each image, places all images on one pixel grid, then matches brightness and color using the stars they share. Different cameras, lenses and nights are fine.',
    'Thêm ảnh…': 'Add images…',
    'Bỏ ảnh đang chọn': 'Remove selected',
    'Máy': 'Camera',
    'Tỉ lệ': 'Scale',
    'Khung ảnh theo:': 'Frame from:',
    'Ảnh mốc': 'Reference image',
    'Kiểu ghép:': 'Combine as:',
    'Tự động': 'Automatic',
    'Tự động: các ảnh chụp những ô trời cạnh nhau thì ghép mosaic, chụp cùng một vùng thì gộp theo ảnh mốc. Ảnh mốc: giữ đúng khung và độ phân giải của ảnh mốc. Mosaic: khung mở rộng để chứa mọi ô. Độ sáng và màu luôn lấy theo ảnh mốc.':
        'Automatic: images of fields side by side are joined as a mosaic, images of the same field are combined on the reference image. Reference image: keeps the exact frame and resolution of the reference image. Mosaic: the frame grows to hold every field. Brightness and color always follow the reference image.',
    'Đối tượng:': 'Object:',
    'Kích thước pixel:': 'Pixel size:',
    'chưa biết': 'unknown',
    'Dùng để định vị sao. App tự điền với máy ảnh phổ biến.': 'Used for plate solving. The app fills it in for common cameras.',
    'Tiêu cự:': 'Focal length:',
    'Tiêu cự ống kính hoặc kính thiên văn. Không biết thì để trống: app tìm theo hình sao (riêng ghép pano thì cần điền).':
        "Focal length of the lens or telescope. Leave it empty if you don't know: the app works it out from the star pattern (panoramas do need it).",
    'Loại ảnh:': 'Image type:',
    'Tinh vân, thiên hà': 'Nebula, galaxy',
    'Cho một ảnh góc rộng. Muốn chỉnh riêng mặt đất thì tích "Giữ tiền cảnh" rồi tô. Không biết tiêu cự thì để trống.':
        'For one wide-angle image. To adjust the land on its own, tick "Keep the foreground" and paint it. Leave the focal length empty if you do not know it.',
    'Lưu dự án tại:': 'Save project in:',
    'Tạo dự án': 'Create project',
    'File ảnh: FITS, TIFF hoặc RAW…': 'Image file: FITS, TIFF or RAW…',
    'Thư mục ảnh…': 'Image folder…',
    'Mở': 'Open',
    ', khung cam là chỗ nghi hỏng': ', orange box marks the suspect area',
    '{name} (kéo sáng để xem{p1})': '{name} (stretched for viewing{p1})',
    '{name}: không mở được ảnh này': '{name}: this image could not be opened',
    'Đang xem ảnh chụp một hay nhiều ô trời…': 'Checking whether the frames show one field or several…',
    'App thấy {n} ô trời cạnh nhau. Mỗi ô được stack riêng rồi ghép lại.':
        'The app found {n} fields of sky side by side. Each one is stacked on its own, then joined.',
    'App thấy {n} ô trời cạnh nhau, Deep-sky chỉ giữ một ô. Muốn ghép hết thì chọn Pano / Mosaic.':
        'The app found {n} fields of sky side by side, and Deep-sky keeps only one of them. To join them all, choose Pano / Mosaic.',
    'Ảnh chụp {n} hướng khác nhau nhưng app chưa định vị được. Nếu là các ô cạnh nhau thì chọn Pano / Mosaic.':
        'The frames point in {n} different directions, but the app could not locate them yet. If they are fields side by side, choose Pano / Mosaic.',
    'Ảnh chụp {n} hướng khác nhau. App stack từng hướng rồi ghép những ô định vị được.':
        'The frames point in {n} different directions. The app stacks each one, then joins the fields it can locate.',
    'App xem lại từng ảnh lúc stack. Nếu mọi ảnh chụp cùng một ô thì stack như thường.':
        'The app checks every frame while stacking. If they all show the same field, it stacks them as usual.',
    'Có {p0} ảnh chụp vùng trời khác hẳn: nên tách ra thư mục riêng.':
        'Frames showing a completely different part of the sky: {p0}. Better to move them to a folder of their own.',
    'Chỉ dùng các nhóm Light. Không cần dark, flat hay toạ độ GPS.':
        'Uses only the Light groups. No darks, flats or GPS position needed.',
    'Các stack và trọng số khi ghép. Stack có sao to, mờ (FWHM cao) thì trọng số thấp hơn.':
        'The stacks and their weight in the combination. A stack with large, soft stars (high FWHM) weighs less.',
    'Từng khung của pano: số sao dùng để định vị và sai số. Khung ít sao vẫn ghép được nhờ khung bên cạnh.':
        'Each frame of the panorama: stars used for plate solving, and the error. Frames with few stars can still be joined through their neighbors.',
    'Trọng số': 'Weight',
    'Có ánh sáng lạ mà các ảnh chụp cạnh nó không có, nên có thể để lại vạch hay mảng sáng trong ảnh cuối. Bấm vào một ảnh để xem, tích để bỏ. Stack lại chạy từ đầu.':
        'These have light in them that the neighboring frames do not, so they may leave a streak or a glow in the final image. Click a frame to view it, tick it to leave it out. Stacking then starts over.',
    'Stack lại': 'Stack again',
    'Chân trời': 'Horizon',
    'Nghiêng chân trời': 'Tilt horizon',
    'Đơn vị độ. Kéo phải: bên phải ảnh hạ xuống': 'In degrees. Drag right: the right side of the image goes down',
    'Cong chân trời': 'Curve horizon',
    'Đơn vị độ. Kéo phải: giữa ảnh nhô lên, hai đầu hạ xuống': 'In degrees. Drag right: the middle rises and both ends go down',
    'Chỉ cần chỉnh khi chân trời bị nghiêng hoặc uốn cong. Ghép lại chạy từ đầu bước Ghép pano.':
        'Only needed when the horizon is tilted or curved. Stitching again reruns the whole Stitch panorama step.',
    'Ghép lại': 'Stitch again',
    'Dự án này ghép bằng cách cũ, chỉ có một kiểu trải ảnh. Cách mới cho chọn kiểu chiếu, khung hình, cỡ ảnh và chỉnh riêng từng vùng. App căn lại từ ảnh RAW; ảnh đã xuất vẫn giữ.':
        'This project was stitched the older way, with only one projection. The new way lets you choose the projection, framing and image size, and adjust each region on its own. The app aligns the RAW files again; exported images are kept.',
    'Chuyển sang cách mới': 'Switch to the new way',
    'Dựng ảnh': 'Build image',
    'Không phải căn lại các tấm: chạy từ bước Dựng khung hình':
        'No need to align the frames again: runs from the Build the view step',
    'App chọn theo phần trời đã chụp.': 'The app chooses based on how much sky was captured.',
    'Tự chọn': 'Automatic choice',
    'Chân trời thẳng. Hợp với pano rộng và thấp; gần đỉnh trời bị kéo ngang.':
        'Straight horizon. Good for wide, low panoramas; stretched sideways near the zenith.',
    'Trải phẳng': 'Flat',
    'Chân trời thẳng, chòm sao và Dải Ngân Hà không bị bẹt. Phần trên cao to ra.':
        'Straight horizon; constellations and the Milky Way are not squashed. High parts grow larger.',
    'Giữ hình dạng': 'Keep shapes',
    'Chân trời cong, trời cao tự nhiên hơn. Hợp với pano nhiều tầng.':
        'Curved horizon, a more natural high sky. Good for panoramas with several rows.',
    'Mắt cá mềm': 'Soft fisheye',
    'Toàn bầu trời': 'Full sky',
    'Đỉnh trời ở giữa, chân trời chạy vòng quanh. Hợp khi chụp gần kín bầu trời.':
        'Zenith in the middle, horizon all around. Good when nearly the whole sky was captured.',
    'Lớn, 40 MP': 'Large, 40 MP',
    'Nhỏ, 12 MP': 'Small, 12 MP',
    'Rất lớn, 80 MP': 'Very large, 80 MP',
    'Vừa, 24 MP': 'Medium, 24 MP',
    'Hướng nhìn': 'View direction',
    'Đơn vị độ. Kéo phải: nhìn sang phải': 'In degrees. Drag right: look to the right',
    'Đơn vị độ. 0: chân trời ở giữa · 90: đỉnh trời ở giữa': 'In degrees. 0: horizon in the middle · 90: zenith in the middle',
    'Độ cao tâm ảnh': 'Center altitude',
    'Kéo khung cắt trên ảnh': 'Drag a crop on the picture',
    'Hiện mọi chỗ đã chụp, kéo cạnh, góc hoặc giữa khung để chọn phần giữ lại. Phím C':
        'Shows everything that was shot; drag an edge, a corner or the middle of the frame to choose what stays. Key C',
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
    'Bớt loang màu và chênh sáng giữa các vùng trời. Tắt để giữ đúng ánh trời máy ghi được. Ảnh xem nhanh ở trang này không thể hiện tuỳ chọn này.':
        'Evens out color blotches and brightness differences across the sky. Turn it off to keep the sky glow exactly as recorded. The quick view on this page does not show this option.',
    'Không còn phần ảnh nào trong khung này. Giảm bớt mức nghiêng hoặc mức cắt.':
        'Nothing of the image is left in this frame. Use less tilt or less cropping.',
    'Ảnh xuất {p0}×{p1}, {p2:.0f} MP. ': 'Output {p0}×{p1}, {p2:.0f} MP. ',
    'Khung này chưa được dựng.': 'This view has not been built yet.',
    'Đây là khung đang dùng.': 'This is the view in use.',
    'Không tìm thấy ảnh RAW gốc của dự án này. Nối lại ổ đĩa hoặc trả thư mục ảnh về chỗ cũ rồi thử lại.':
        'The original RAW files of this project were not found. Reconnect the drive or put the image folder back, then try again.',
    'Lượt': 'Sweep',
    'Sai số': 'Error',
    'chỉ mặt đất': 'land only',
    'trời và đất': 'sky and land',
    'không rõ': 'unknown',
    'Chưa ghép pano. Bấm "Chạy tất cả" trước.': 'The panorama is not stitched yet. Click "Run all" first.',
    'Chưa có ảnh pano': 'No panorama yet',
    ' Không định vị được nên bỏ: {p0}.': ' Could not be located and was left out: {p0}.',
    'Tệp trung gian không còn. Bấm "Chạy tất cả" để tạo lại.':
        'Intermediate files are gone. Click "Run all" to create them again.',
    'Sai số tính bằng phút cung, càng nhỏ càng khớp. Vạch cam trên ảnh giữa là ranh giới app dùng để tách trời và đất.':
        'The error is in arcminutes; smaller is better. The orange line on the center image is the border the app uses between sky and land.',
    'Pano đã ghép, chưa chỉnh màu': 'Stitched panorama, colors not adjusted',
    'Chưa tách trời và đất. Bấm "Chạy tất cả" trước.': 'Sky and land are not separated yet. Click "Run all" first.',
    'Chưa có ảnh: bấm "Chạy tất cả"': 'No image yet: click "Run all"',
    'Ảnh chưa chỉnh (kéo sáng tự động)': 'Unedited image (auto stretch)',
    'App đã định vị được sao nên biết Dải Ngân Hà nằm ở đâu.': 'The app located the stars, so it knows where the Milky Way is.',
    'App không định vị được sao nên tìm Dải Ngân Hà theo độ sáng. Ảnh vẫn chỉnh được bình thường.':
        'The app could not locate the stars, so it finds the Milky Way by brightness. You can still edit the image as usual.',
    'Ảnh đã mở, chưa chỉnh màu': 'Opened image, colors not adjusted',
    'Không có ảnh xem nhanh': 'No quick view available',
    'Bước đã xong được giữ lại. Đổi thiết lập của bước nào thì chỉ chạy lại từ bước đó.':
        "Finished steps are kept. When you change a step's settings, only that step and the ones after it run again.",
    'Bước': 'Step',
    'Thời gian': 'Time',
    'Trạng thái': 'Status',
    'Đối tượng, vd. M42': 'Object, e.g. M42',
    'Tên đối tượng để định vị sao': 'Object name for plate solving',
    'Định vị lại': 'Solve again',
    'Đầy đủ dữ liệu nhất, cho Siril, PixInsight': 'The most complete data, for Siril, PixInsight',
    'JPG nhỏ': 'Small JPG',
    'Đã kéo sáng, để xem nhanh': 'Stretched, for a quick look',
    'Lưu vào thư mục output của dự án': "Save in the project's output folder",
    'Đổi nơi lưu…': 'Change folder…',
    'Xuất ảnh đã ghép': 'Export combined image',
    'Lưu ảnh ngay sau khi ghép, chưa chỉnh gì': 'Save the image right after combining, with no edits',
    'Mở thư mục': 'Open folder',
    'Đổi sang cách của Astro Studio': "Switch to Astro Studio's method",
    'Chạy lại từ bước đã chọn': 'Run from selected step',
    'Chọn một dòng trong bảng trên trước': 'Select a row in the table above first',
    'Ảnh giữa là phần nền sáng (ô nhiễm ánh sáng, gradient) đã được gỡ. Nếu thấy hình tinh vân hay thiên hà trong đó thì là đã gỡ quá tay: tăng độ mượt, giảm bậc hoặc đổi cách gỡ.':
        'The center image is the sky glow (light pollution, gradient) that was removed. If you can see the shape of the nebula or galaxy in it, too much was removed: raise the smoothness, lower the degree or change the method.',
    'Cách gỡ nền:': 'Method:',
    'Nhận bụi mờ':
        'Take in faint dust',
    'Càng cao thì bụi càng mờ cũng được tính là vật thể: giữ màu, không bị làm tối theo nền':
        'The higher, the fainter the dust that counts as object: it keeps its colour and is not darkened with the sky',
    'Độ mềm mép mask':
        'Mask feather',
    'Mask là vùng app coi là vật thể. Kéo trái: mép gọn · Kéo phải: mép tan rộng':
        'The mask is what the app takes for the object. Left: a tight edge · Right: a wide fade',
    'Xem mask':
        'Show mask',
    'Phủ đỏ lên vùng app coi là vật thể. Ảnh xuất ra không bị ảnh hưởng':
        'Covers in red what the app takes for the object. The exported picture is not affected',
    'Giữ bụi':
        'Keep dust',
    'Chỉ gỡ độ dốc của nền trời và độ tối góc của ống kính, đo sau khi đã tách sao. Bụi mờ và tinh vân rộng được giữ lại. Nền loang phức tạp thì dùng cách khác.':
        'Takes off only the slope of the sky and the dark corners of the lens, measured once the stars are out. Faint dust and wide nebulae stay. For a blotchy sky, use another way.',
    'Tự động (Astro Studio)': 'Automatic (Astro Studio)',
    'Bậc đa thức:': 'Polynomial degree:',
    'Độ mượt:': 'Smoothness:',
    'San nền (ảnh chụp không có flat)': 'Flatten sky (shot without flats)',
    'App tự bật khi ảnh máy ảnh không có flat': 'Switched on automatically for camera images without flats',
    'Khử tối góc còn sót. Nên tắt nếu tinh vân phủ gần kín khung, vì phần mờ có thể bị trừ theo.':
        'Removes leftover vignetting. Better off when a nebula nearly fills the frame, because its faint parts could be subtracted too.',
    'Gỡ nền lại và chạy tiếp': 'Redo gradient and continue',
    'Định vị & cân màu': 'Plate solve & color',
    'Màu thật của máy ảnh': 'True camera colors',
    'Tách phần màu bị lẫn trong cảm biến, nên tinh vân và sao rực đúng màu':
        'Separates the colors that mix in the sensor, so nebulae and stars show their proper, vivid color',
    'Tắt nếu ảnh đã được phần mềm khác chuyển màu. Bật cho dự án cũ sẽ đổi màu ảnh; các ảnh đã xuất vẫn giữ.':
        'Turn it off if other software has already converted the colors. Turning it on for an older project changes its colors; exported images are kept.',
    'Cân màu lại và chạy tiếp': 'Redo color and continue',
    'Kiểu ảnh': 'Style',
    'Vùng chỉnh': 'Region',
    'Đường chân trời': 'Horizon line',
    'Các thanh của vùng: {gname}': 'Sliders of the region: {gname}',
    'Vùng {gname}': '{gname} region',
    'Vẽ ranh giới app dùng để tách trời và đất': 'Draw the border the app uses between sky and land',
    'Xem vùng đã chọn': 'Show the selected region',
    'Phủ đỏ phần ảnh mà các thanh của vùng này chỉnh tới, càng đỏ càng nhiều. Ảnh xuất ra không bị ảnh hưởng.':
        'Lays red over the part of the picture the sliders of this region reach: the redder, the more. The exported image is not affected.',
    'Tô thêm hay tẩy bớt ngay trên ảnh. Mép mềm app tự làm lại sau mỗi nét.':
        'Paint more on or wipe some off, right on the picture. The app makes the soft edge again after every stroke.',
    'Khoanh lại cho sát': 'Fit to the light',
    'Dự án này còn dùng vùng Ngân Hà kiểu cũ, một dải rộng. Bấm để app khoanh theo ánh sáng trong ảnh: '
    'ôm từng đám sao, chừa khe bụi và mây. Hoàn tác được.':
        'This project still uses the older Milky Way region, one wide stripe. Press to have the app follow the light in the picture: '
        'every star cloud in, dust lanes and clouds out. You can undo it.',
    'Vùng này đang theo chỗ bạn đã sửa.': 'This region follows what you painted.',
    'Sao và mặt đất đã tách từ lúc ghép ảnh, ở đây chỉ xem được, không sửa được.':
        'The stars and the land were separated when the photos were stacked. Here you can look at them, not change them.',
    'Phần đỏ là vùng được chỉnh. Cọ: tô thêm · Tẩy: bỏ bớt · Mép tự mềm':
        'Red is edited. Brush adds · Eraser removes · Edges stay soft',
    'Ảnh này hầu như không có Ha. Máy ảnh chưa độ thường không ghi được.':
        'This image has almost no Ha. Unmodified cameras usually cannot record it.',
    'Chọn màu để chỉnh: {gname}': 'Choose a color to adjust: {gname}',
    'Bỏ chỉnh sửa vừa rồi (Ctrl+Z)': 'Undo the last edit (Ctrl+Z)',
    'Khôi phục chỉnh sửa vừa hoàn tác (Ctrl+Y)': 'Redo the undone edit (Ctrl+Y)',
    'Trả mọi thanh về mặc định. Có thể hoàn tác.': 'Reset every slider to its default. Can be undone.',
    'Chỉnh ảnh gốc đúng như bản xem trước rồi xuất tệp (Ctrl+R)':
        'Edit the original exactly like the preview, then export the files (Ctrl+R)',
    ' Màu trời là màu của kiểu ảnh, không phải màu máy ghi được.': ' The sky color comes from the style, not from the camera.',
    'Cơ bản': 'Basic',
    'Nâng cao': 'Advanced',
    'Chỉ các thanh hay dùng': 'Only the common sliders',
    'Thêm các thanh ít dùng': 'Adds the less common sliders',
    'Cơ bản: chỉ các thanh hay dùng': 'Basic: only the common sliders',
    'Nâng cao: mọi thanh': 'Advanced: every slider',
    'Lớp': 'Layer',
    'Chỉ lớp này': 'This layer',
    'Chỉ hiện lớp đang chỉnh. Ảnh xuất ra không bị ảnh hưởng':
        'Shows only the layer you are editing. The exported image is not affected',
    'Vừa kéo vừa thấy cả ảnh': 'See the whole image while you drag',
    'Đang chọn: Đỏ. Khí hydro (Ha)': 'Selected: Red. Hydrogen gas (Ha)',
    'Làm đều nền trời': 'Even out the sky background',
    'Đang cập nhật…': 'Updating…',
    'TIF 16-bit để chỉnh tiếp (Photoshop, Lightroom), JPG để chia sẻ.':
        '16-bit TIF for further editing (Photoshop, Lightroom), JPG for sharing.',
    'Tên tệp:': 'File name:',
    'Chất lượng JPG:': 'JPG quality:',
    'Tệp đã xuất': 'Exported files',
    'Chưa có.': 'None yet.',
    'Mở hoặc tạo dự án để xem ảnh': 'Open or create a project to see an image',
    'Ảnh mới nhất của dự án': 'Latest image of the project',
    'Chưa có ảnh': 'No image yet',
    'Kéo thư mục ảnh hoặc file ảnh vào đây để bắt đầu,\nhoặc mở một dự án ở bảng bên phải':
        'Drag an image folder or an image file here to start,\nor open a project in the panel on the right',
    'Chỉ sang trang Xuất ảnh (Alt+→). Muốn ghi các chỉnh sửa vào ảnh thì bấm "Lưu và xuất".':
        'Only opens the Export page (Alt+→). To write the adjustments into the picture, click "Save and export".',
    'Chọn file ảnh ở trên trước.': 'Choose an image file above first.',
    'Chọn thư mục ảnh ở trên trước.': 'Choose an image folder above first.',
    ' Không có flat: app tự bù tối góc khi tách trời và đất, vết bụi vẫn còn.':
        ' No flats: the app evens out vignetting when it separates sky and land, but dust spots remain.',
    'Màu & nền…': 'Color & background…',
    'Đổi cách gỡ nền, tắt San nền hoặc cân màu lại': 'Change how the gradient is removed, turn Flatten sky off, or redo the color',
    '{p0} · {done}/{p2} bước xong': '{p0} · {done}/{p2} steps done',
    'Đang mở dự án "{p0}". Phần dưới để tạo một dự án khác.':
        'The project "{p0}" is open. Use the form below to create another one.',
    'Chưa có bước nào xong': 'No finished steps yet',
    'Ảnh đã xuất lần trước': 'Previously exported image',
    'Sau bước {p0}: {p1}': 'After step {p0}: {p1}',
    'Đang chạy dự án này. Bấm "Dừng" hoặc chờ xong rồi mở dự án khác.':
        'This project is running. Click "Stop" or wait until it finishes before opening another one.',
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
    'Chọn một ảnh, hoặc nhiều FITS để ghép': 'Choose one image, or several FITS to combine',
    'Ảnh FITS, TIFF, RAW ({p0});;FITS ({p1});;TIFF ({p2});;RAW máy ảnh ({p3})':
        'FITS, TIFF, RAW images ({p0});;FITS ({p1});;TIFF ({p2});;Camera RAW ({p3})',
    'Chọn thư mục ảnh': 'Choose the image folder',
    'Chọn ảnh đã stack để ghép': 'Choose stacked images to combine',
    'Ảnh FITS (*.fit *.fits *.fts *.FIT *.FITS *.FTS)': 'FITS images (*.fit *.fits *.fts *.FIT *.FITS *.FTS)',
    'Không đọc được: ': 'Could not read: ',
    'Tự chọn: phủ rộng nhất ({auto})': 'Automatic: widest coverage ({auto})',
    '{n} ảnh': 'Images: {n}',
    '{p0} máy ({p1})': 'Cameras: {p0} ({p1})',
    '{todo} ảnh chưa định vị sao: app tự định vị, vài giây mỗi ảnh':
        'Not plate solved yet: {todo}, the app does it itself in a few seconds per image',
    ' Định vị xong app mới biết các ảnh có phải mosaic không.':
        ' The app can tell whether this is a mosaic once they are solved.',
    ' Thấy {p0} ô trời cạnh nhau: app sẽ ghép mosaic.': ' Found {p0} fields side by side: the app will join them as a mosaic.',
    ' Các ảnh chụp cùng một vùng trời.': ' All images show the same field.',
    ' {p0} ảnh chụp vùng trời khác, không chạm các ảnh còn lại nên không ghép vào được.':
        ' Images of a different part of the sky, not touching the others, so they cannot be combined: {p0}.',
    'Đang mở {p0}…': 'Opening {p0}…',
    '{p0} (kéo sáng tự động, chưa xử lý)': '{p0} (auto stretch, unprocessed)',
    '{p0}: không mở được ({m})': '{p0}: could not be opened ({m})',
    'Chọn ít nhất hai ảnh để ghép.': 'Choose at least two images to combine.',
    'Chọn nơi lưu dự án.': 'Choose where to save the project.',
    'Thư mục này đã có dự án. Mở dự án đó, hoặc chọn thư mục khác.':
        'This folder already has a project. Open that project, or choose another folder.',
    'Không tạo được dự án: {e}': 'Could not create the project: {e}',
    'Không thấy file hay thư mục này. Kiểm tra lại đường dẫn.': 'This file or folder was not found. Check the path.',
    'Đang quét…': 'Scanning…',
    'Đang đọc ảnh…': 'Reading the image…',
    'Không đọc được: {m}': 'Could not read: {m}',
    'Loại khung': 'Frame type',
    'Thư mục không có ảnh thô để stack nên app chuyển sang Ảnh đã stack. ':
        'The folder has no raw frames to stack, so the app switched to Stacked image. ',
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
    'Không thấy CALI_FRAME nên stack không có dark và flat.': 'No CALI_FRAME found, so the stack has no darks or flats.',
    'Dwarf 3: {p0} phiên. {cal}': 'Dwarf 3, sessions: {p0}. {cal}',
    'màu': 'color',
    'đơn sắc': 'mono',
    'một khung RAW, chưa stack': 'a single RAW frame, not stacked',
    ' Chỉ có một khung nên nhiều nhiễu hơn ảnh stack. Không có flat nên tối góc được xử lý ở bước San nền.':
        ' A single frame has more noise than a stack. There are no flats, so vignetting is handled in the Flatten sky step.',
    ' Ảnh 8-bit thường là ảnh đã chỉnh xong: app còn kéo sáng thêm nên dễ cháy. Nên dùng TIFF 16 hoặc 32-bit chưa kéo sáng.':
        ' An 8-bit image has usually been edited already: the app stretches it further, so it may burn out. Better to use a 16 or 32-bit TIFF that is not stretched.',
    ' App coi file TIFF là ảnh tuyến tính (chưa kéo sáng).': ' The app treats a TIFF file as a linear image (not stretched).',
    ' File còn ở dạng CFA (chưa debayer) nên ảnh sẽ ra đen trắng; nên stack lại từ ảnh thô.':
        ' The file is still CFA data (not debayered), so the result will be black and white; better to stack the raw frames again.',
    ' File không ghi số khung. Nếu đây chỉ là một khung thì nên chọn thư mục ảnh thô.':
        ' The file does not say how many frames it holds. If this is a single frame, choose the folder of raw frames instead.',
    ' Ảnh stack từ máy ảnh: app tự bật San nền. Nếu lúc stack đã dùng flat thì tắt ở menu Xem → Màu & nền.':
        ' Camera stack: the app switches on Flatten sky. If flats were used in stacking, turn it off in View → Color & background.',
    ' File không ghi tiêu cự hoặc kích thước pixel: app tự tìm theo hình sao. Biết thì điền bên dưới để bước định vị sao nhanh hơn.':
        ' The file has no focal length or pixel size: the app works them out from the star pattern. If you know them, fill them in below to speed up plate solving.',
    'Không thấy ảnh RAW, FITS, TIF, Dwarf hay Seestar trong thư mục này.': 'No RAW, FITS, TIF, Dwarf or Seestar images in this folder.',
    'Kéo một file ảnh (FITS, TIFF, RAW), hoặc nhiều FITS để ghép, vào cửa sổ, hoặc bấm "Chọn…"':
        'Drag an image file (FITS, TIFF, RAW), or several FITS to combine, into the window, or click "Browse…"',
    'Kéo thư mục ảnh vào cửa sổ, hoặc bấm "Chọn…"': 'Drag an image folder into the window, or click "Browse…"',
    'ảnh gốc': 'original image',
    'ảnh xem trước nhúng của máy': "the camera's embedded preview",
    'xem nhanh, kéo sáng tự động': 'quick view, auto stretch',
    '{p0} ({p1}, chưa xử lý)': '{p0} ({p1}, unprocessed)',
    '{p0}: không có ảnh xem trước': '{p0}: no preview image',
    'Ảnh light đầu tiên: {p0} (ảnh xem trước của máy, chưa xử lý)': 'First light frame: {p0} (camera preview, unprocessed)',
    'Ảnh light đầu tiên: {p0} (dựng từ RAW, chưa xử lý)': 'First light frame: {p0} (made from the RAW file, unprocessed)',
    '{p0}: không có ảnh xem trước nhúng': '{p0}: no embedded preview image',
    'Không có trong danh mục Messier/NGC/IC. Vẫn chạy được: app tự dò vị trí theo các sao trong ảnh.':
        'Not in the Messier/NGC/IC catalogs. It still works: the app finds the position from the stars in the image.',
    'Có thể để trống: app tự dò vị trí theo các sao trong ảnh.':
        'Can be left empty: the app finds the position from the stars in the image.',
    'Chưa chọn phiên nào.': 'No session selected.',
    ' Các phiên khác bộ lọc sẽ được stack riêng rồi ghép.':
        ' Sessions with different filters are stacked separately, then combined.',
    'Chưa có nhóm nào là Light.': 'No group is set to Light.',
    '{p0} ảnh light · dữ liệu vào {p1:.1f} GB · cần trống tạm ~{p2} GB · ước tính {p3}.{warn}':
        'Light frames: {p0} · input {p1:.1f} GB · temporary space ~{p2} GB · estimated {p3}.{warn}',
    'Ảnh đơn sắc không dùng được loại "{MW_NAME}". Chọn loại ảnh khác.':
        'A mono image cannot use the type "{MW_NAME}". Choose another image type.',
    'Chọn ít nhất một phiên.': 'Select at least one session.',
    'Cần ít nhất một nhóm là Light.': 'At least one group must be Light.',
    'Ảnh không ghi tiêu cự. Điền tiêu cự ống kính ở ô bên dưới để app định vị sao.':
        'The images have no focal length. Enter the focal length of the lens below so the app can locate the stars.',
    'Chọn cách trải pano lên ảnh. Ảnh giữa đổi theo ngay; các tấm không phải căn lại.':
        'Choose how the panorama is laid out. The center image follows at once; the frames are not aligned again.',
    ' (mốc)': ' (reference)',
    'Dự án này mở từ một ảnh đã stack sẵn nên không có stack nào để kiểm tra. Ảnh giữa là ảnh đã mở.':
        'This project was opened from a stacked image, so there are no stacks to check. The center image is the opened image.',
    'Chưa mở ảnh': 'Image not opened yet',
    'Ảnh đã mở (kéo sáng tự động, chưa xử lý)': 'Opened image (auto stretch, unprocessed)',
    'Chưa có stack nào. Bấm "Chạy tất cả" để stack trước.': 'No stacks yet. Click "Run all" to stack first.',
    'Ghép theo toạ độ sao (plate solve): sau khi khớp, sao của các stack lệch nhau {p0:.2f} px (trung vị). Trọng số tính theo nhiễu và độ nét đo bằng giây cung, nên so được giữa các máy. Ảnh giữa: độ phủ sau khi ghép.':
        'Combined by star coordinates (plate solve): once matched, stars in the stacks differ by {p0:.2f} px (median). Weights come from noise and sharpness in arcseconds, so different cameras can be compared. Center image: coverage after combining.',
    'Mosaic {p0} ô, giữ {p1:.0f} % vùng trời đã chụp sau khi cắt viền trống. Sao của các ô lệch nhau nhiều nhất {p2:.2f} px. Ảnh giữa: độ phủ sau khi ghép.':
        'Mosaic of {p0} fields, keeping {p1:.0f}% of the captured sky after the empty edges are cropped. Stars in the fields differ by {p2:.2f} px at most. Center image: coverage after combining.',
    ' {out} stack không ghép vào được, xem lý do ở nhật ký trang Chạy.':
        ' Stacks that could not be joined: {out}, see the reason in the log on the Run page.',
    'Ảnh giữa: độ phủ sau khi ghép (càng sáng càng nhiều khung chồng lên). Viền được cắt ở vùng phủ dưới 45%.':
        'Center image: coverage after combining (brighter means more overlapping frames). Edges with coverage below 45% are cropped.',
    'Chưa có ảnh độ phủ': 'No coverage image yet',
    'Độ phủ của ảnh ghép': 'Coverage of the combined image',
    '○ chưa chạy': '○ not run',
    '● cần chạy lại': '● needs rerun',
    '✕ lỗi': '✕ error',
    '– đã tắt': '– switched off',
    '! bỏ qua': '! skipped',
    '◐ đang chạy': '◐ running',
    '{p0} bị lỗi: {p1}': '{p0} failed: {p1}',
    '\nSửa nguyên nhân rồi bấm "Chạy tất cả": các bước đã xong được giữ, app chạy tiếp từ bước lỗi.':
        '\nFix the cause, then click "Run all": finished steps are kept and the app continues from the failed step.',
    'Chưa định vị được sao trong ảnh này. App vẫn chạy tiếp và cân màu theo các sao trong ảnh. Muốn màu chuẩn hơn: nhập tên đối tượng rồi bấm "Định vị lại".':
        'The stars in this image could not be located. The app carries on and calibrates color from the stars in the image. For more accurate color, enter the object name and click "Solve again".',
    'Lần chạy trước chưa có danh mục sao nên app cân màu theo các sao trong ảnh. ':
        'There was no star catalog during the last run, so the app calibrated color from the stars in the image. ',
    'Tải danh mục ở dưới rồi định vị lại để có màu chuẩn hơn.':
        'Download the catalog below, then solve again for more accurate color.',
    'Danh mục đã có: bấm "Định vị lại" để có màu chuẩn hơn.':
        'The catalog is here now: click "Solve again" for more accurate color.',
    'ảnh đã stack': 'stacked image',
    'Lưu vào: {p0}': 'Save in: {p0}',
    'output của dự án': "the project's output folder",
    'Đang xuất…': 'Exporting…',
    'Không chọn loại tệp nào: app không xuất ở bước này.': 'No file type selected: the app exports nothing at this step.',
    '\nFITS và TIF chưa kéo sáng nên mở ra nhìn tối.': '\nFITS and TIF are not stretched, so they look dark when opened.',
    '\nĐây là bản trước khi đổi thiết lập.': '\nThis version was made before the settings changed.',
    'Chưa có tệp {what}.': 'No {what} files yet.',
    'Ghép xong là app xuất ngay các tệp đã chọn, chưa chỉnh gì, rồi chạy tiếp.':
        'As soon as combining is done, the app exports the selected files with no edits, then carries on.',
    'Pano đã ghép': 'Stitched panorama',
    'Ảnh đã stack': 'Stacked image',
    'Xuất pano đã ghép': 'Export stitched panorama',
    'Xuất ảnh đã stack': 'Export stacked image',
    'Nơi lưu ảnh đã ghép': 'Folder for the combined image',
    'Không xuất được: {error}': 'Could not export: {error}',
    'Đã xuất vào {p0}': 'Exported to {p0}',
    'Đã có danh mục sao Gaia': 'The Gaia star catalog is ready',
    'Không có "{name}" trong danh mục Messier/NGC/IC. Thử tên khác, vd. M42 hay NGC 7000.':
        '"{name}" is not in the Messier/NGC/IC catalogs. Try another name, e.g. M42 or NGC 7000.',
    'Đang xuất ảnh đã ghép. Chờ xong rồi bấm chạy lại.':
        'The combined image is being exported. Wait until it is done, then click run again.',
    'Đang chuẩn bị…': 'Preparing…',
    'Đã dừng. Bước đang chạy dở sẽ chạy lại từ đầu lần sau.': 'Stopped. The interrupted step starts over next time.',
    'Có lỗi, xem trang Chạy': 'Something went wrong, see the Run page',
    'Đang chạy: {name}': 'Running: {name}',
    'còn ~{p0} phút': '~{p0} min left',
    'sắp xong': 'almost done',
    '  (bước {p0}/{p1})': '  (step {p0}/{p1})',
    '◐ đang chạy {p0}{p1}%': '◐ running {p0}{p1}%',
    'Đã xong tất cả các bước': 'All steps are done',
    'Có bước bị lỗi, xem trang Chạy': 'A step failed, see the Run page',
    'Chạy bị ngắt (mã {code})': 'The run was interrupted (code {code})',
    'Chạy bị ngắt (mã {code}): {p1}': 'The run was interrupted (code {code}): {p1}',
    'Ảnh này đã cân màu theo sao lúc tách trời và đất; màu chỉnh ở trang Hoàn thiện.':
        'This image was color calibrated when sky and land were separated; adjust colors on the Finish page.',
    'Dự án pano cân màu theo sao lúc ghép; quầng sáng chỉnh ở trang Hoàn thiện.':
        'Panoramas are color calibrated while stitching; adjust the glow on the Finish page.',
    'Chưa chạy bước gỡ nền': 'The gradient step has not run yet',
    'Phần nền đã gỡ: màu càng vàng là nền càng sáng (đã phóng đại)':
        'Removed background: more yellow means brighter (exaggerated)',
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
    'Tự tìm vùng tinh vân, thiên hà rồi gỡ ánh sáng đô thị và tối góc quanh nó, kể cả nền cong. Chạy vài giây, không cần công cụ ngoài. Tinh vân phủ gần kín khung: tăng độ mượt.':
        'Finds the nebula or galaxy by itself, then removes city light and vignetting around it, curved backgrounds included. Takes a few seconds and needs no other tools. If a nebula nearly fills the frame, raise the smoothness.',
    'Một mặt phẳng hoặc đa thức bậc thấp: an toàn khi vật thể phủ gần kín khung, nhưng không gỡ được tối góc hay nền cong.':
        'A flat plane or a low-degree polynomial: safe when the object nearly fills the frame, but it cannot remove vignetting or a curved background.',
    'Dự án này không có bước hoàn thiện': 'This project has no finish step',
    ' Ảnh đã xuất vẫn còn.': ' Exported images are still there.',
    'Tệp trung gian của {p0} bước không còn trong thư mục dự án.{kept} Bấm "Chạy tất cả" để tạo lại':
        'Intermediate files of {p0} steps are no longer in the project folder.{kept} Click "Run all" to create them again',
    ', lần trước mất khoảng {p0}.': ', last time it took about {p0}.',
    'Chưa có ảnh để chỉnh. Bấm "Chạy tất cả" trước.': 'There is no image to edit yet. Click "Run all" first.',
    'App đang chạy các bước trước. Xong là chỉnh được.': 'The app is running the earlier steps. You can edit once they are done.',
    'Chưa có ảnh để chỉnh': 'No image to edit yet',
    'Đang mở ảnh để xem trước…': 'Opening the image for the preview…',
    'Đang mở bản xem trước…': 'Opening the preview…',
    'Không tạo được ảnh xem trước: {p0}': 'Could not create the preview: {p0}',
    'Chỉnh cả ảnh': 'Adjusts the whole image',
    'Ánh sáng đỏ của khí hydro trong tinh vân.': 'The red light of hydrogen gas in nebulae.',
    'Phần còn lại của đối tượng: bụi, tinh vân phản xạ, thân thiên hà.':
        'The rest of the object: dust, reflection nebulae, the body of a galaxy.',
    'Chỉ chỉnh nền trời.': 'Adjusts only the sky background.',
    'Chỉ chỉnh các ngôi sao.': 'Adjusts only the stars.',
    ' Đối tượng được làm tối bớt để dễ nhìn nền.': ' The object is dimmed to make the background easier to see.',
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
    '{what}, bản thu nhỏ': '{what}, reduced size',
    'App đang chạy. Chờ xong mới xuất được.': 'The app is running. You can export once it is done.',
    'Đây là bản xem trước thu nhỏ. Bấm "Lưu và xuất" để làm trên ảnh gốc.':
        'This is a reduced-size preview. Click "Save and export" to apply it to the original.',
    'lần xuất gần nhất': 'latest export',
    ', chưa cắt viền': ', edges not cropped',
    'Ảnh đầy đủ {p0}×{p1} ({when})': 'Full image {p0}×{p1} ({when})',
    ', chưa có các chỉnh sửa mới': ', without the newest edits',
    'Chưa xuất ảnh': 'Not exported yet',
    'Ảnh đã xuất': 'Exported image',
    'Kiểm tra công cụ:': 'Checking tools:',
    ' (có {n}/48 vùng trời, vùng khác cân màu bằng PCC)': ' ({n}/48 sky regions present, the others use PCC for color)',
    ' (không có, không bắt buộc)': ' (not installed, optional)',
    '✕ THIẾU': '✕ MISSING',
    'Thiếu công cụ: ': 'Missing tools: ',
    'Đủ công cụ, sẵn sàng chạy': 'All tools found, ready to run',
    'Dự án đang chạy. Dừng và đóng app?': 'The project is running. Stop it and close the app?',
    'Bước đang chạy dở sẽ phải chạy lại từ đầu lần sau. Các bước đã xong vẫn giữ.':
        'The interrupted step starts over next time. Finished steps are kept.',
    'Dừng và đóng': 'Stop and close',
    'Chạy tiếp': 'Keep running',
    'Có sẵn': 'Solved',
    'App sẽ định vị': 'App will solve it',
    'App tự dò': 'App will find it',
    '{sec:.0f} giây': '{sec:.0f} s',
    '{p0:.0f} phút': '{p0:.0f} min',
    '{p0} giờ {p1} phút': '{p0} h {p1} min',
    'không đọc được một tệp ảnh (có thể tải dở). ': 'an image file could not be read (the download may be incomplete). ',
    'thiếu tệp. ': 'a file is missing. ',
    'App gặp lỗi ở thao tác vừa rồi ({p0}: {e}). Chi tiết nằm trong Nhật ký.':
        'The app hit an error in the last action ({p0}: {e}). Details are in the Log.',
    'App chưa có danh mục sao Gaia. Cần nó để định vị ảnh, cân màu chuẩn theo sao, ghép pano, mosaic và ảnh từ nhiều máy. Chưa tải thì ảnh thường vẫn chạy được, app cân màu theo các sao trong ảnh.':
        'The app does not have the Gaia star catalog yet. It is needed to plate solve images, calibrate color accurately from the stars, and join panoramas, mosaics and images from several cameras. Ordinary images still work without it; the app then calibrates color from the stars in the image.',
    'Mất kết nối, đang thử lại…': 'Connection lost, trying again…',
    'Đang kiểm tra và giải nén {p0}%': 'Checking and unpacking {p0}%',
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
    'Ẩn tới lần mở app sau. Vẫn tìm lại được trong menu Trợ giúp.': 'Hide until the app is opened again. The Help menu still finds it.',
    'Tải tệp mới ở trang của app rồi dùng thay tệp cũ.':
        'Download the new file from the app\'s page and use it instead of the old one.',
    'Tải bản mới ở trang của app rồi chép đè vào thư mục Ứng dụng.':
        'Get the new version from the app\'s page and put it in the Applications folder in place of this one.',
    'App này chạy từ thư mục chép hoặc mã nguồn nên không tự cài được. Tải bộ cài ở trang của app.':
        'This copy runs from a copied folder or from source, so it cannot update itself. Get the setup file from the app page.',
    'Đã tải xong. App sẽ đóng, cài trong một đến hai phút rồi tự mở lại dự án đang làm.':
        'Downloaded. The app will close, install for one to two minutes, then open your current project again.',
    'Đang dùng bản {v}. Trong lúc tải vẫn làm việc bình thường.': 'You have version {v}. You can keep working while it downloads.',
    'Mở trang tải': 'Open download page',
    'Cài và mở lại': 'Install and restart',
    'Tải bản mới ({p0})': 'Download update ({p0})',
    'App đang chạy dở việc khác. Xong rồi bấm lại để cài bản mới.': 'The app is still busy. Press again when it has finished to install the update.',
    'Windows không cho mở tệp cài ({e}). Mở lại app rồi thử lại, hoặc tải bộ cài ở {p0}':
        'Windows did not allow the setup file to start ({e}). Open the app and try again, or get the setup file from {p0}',
    'Đang dừng…': 'Stopping…',
    'Tiến độ tải danh mục sao': 'Star catalog download progress',
    'Dừng tải': 'Stop download',
    'Đã tải {p0} / {p1}, phần này được giữ.': 'Downloaded {p0} / {p1}, this part is kept.',
    'Tải một lần, {p0}, từ zenodo.org (nhóm Siril, dữ liệu Gaia DR4). Ổ đĩa cần trống {p1}.':
        'A one-time download of {p0} from zenodo.org (Siril team, Gaia DR4 data). Needs {p1} of free disk space.',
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
    'Mặc định: {value}. Nhấp đúp vào thanh để trả về.': 'Default: {value}. Double-click the slider to reset it.',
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
    'Thêm một thanh dưới ảnh: tên ảnh, máy chụp, tiêu cự, số tấm, ISO, ngày, nơi chụp, người chụp. Tệp TIF giữ nguyên.': 'Adds a bar below the image: title, camera, focal length, number of images, ISO, date, place, photographer. The TIF stays as it is.',
    'Thanh thông tin:': 'Info bar:',
    'Tên ảnh:': 'Title:',
    'Nơi chụp:': 'Place:',
    'Người chụp:': 'Photographer:',
    'Logo:': 'Logo:',
    'Chọn ảnh logo…': 'Choose logo image…',
    'Chọn ảnh logo': 'Choose logo image',
    'Ghi tên vật thể lên ảnh': 'Write object names on the image',
    'Tên thiên hà, tinh vân, cụm sao và sao sáng, kèm vòng tròn đúng cỡ. Chỉ có khi app đã định vị được ảnh.': 'Names of galaxies, nebulae, clusters and bright stars, with circles of their true size. Only when the app has located the image in the sky.',
    'Chưa ghi được tên vật thể: app chưa định vị được ảnh này trên bầu trời.': 'Object names are not available: the app has not located this image in the sky.',
    'Không đọc được ảnh logo này.': 'This logo image cannot be read.',
    'Xem thử ảnh xuất': 'Preview of the export',
    'Xem thử ảnh xuất, bản thu nhỏ': 'Preview of the export, small copy',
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
    'App sẽ đóng và mở lại ngay, dự án đang mở vẫn giữ nguyên.':
        'The app closes and opens again right away. Your open project is kept as it is.',
    'Khởi động lại': 'Restart now',
    'Để sau': 'Later',
    'Đã lưu. Ngôn ngữ mới dùng từ lần mở app sau.': 'Saved. The new language is used the next time you open the app.',
    'Ghép vệt sao':
        'Star trails',
    'Vệt sao':
        'Trails',
    'Độ sáng vệt':
        'Trail brightness',
    'Vệt mờ':
        'Faint trails',
    'Kéo trái: chỉ còn vệt của các sao sáng, trời thoáng hơn':
        'Left: only the trails of bright stars stay, for a calmer sky',
    'Độ bão hoà vệt':
        'Trail saturation',
    'Màu thật của từng ngôi sao: lam, trắng, vàng, cam':
        'The real color of each star: blue, white, yellow, orange',
    'Đuôi sao chổi':
        'Comet tail',
    'Phải: vệt mờ ở đầu, sáng dần về cuối · Trái: ngược lại':
        'Right: faint at the start, brighter to the end · Left: the other way round',
    'Thon hai đầu':
        'Tapered ends',
    'Vệt mờ dần ở cả hai đầu':
        'Trails fade out at both ends',
    'Nét đứt':
        'Dashed',
    'Chia mỗi vệt thành nhiều nét ngắn':
        'Breaks each trail into short strokes',
    'Sao ở cuối vệt':
        'Star at the end',
    'Ngôi sao sáng rõ ở cuối, vệt phía sau dịu đi':
        'A clear star at the end, with a softer trail behind it',
    'Chỉ nền trời phía sau, vệt sao giữ nguyên':
        'Only the sky behind; the trails stay as they are',
    'Độ bão hoà nền trời':
        'Sky saturation',
    'Trái hết: nền trời xám':
        'Far left: a gray sky',
    'Độ bão hoà mặt đất':
        'Land saturation',
    'Trái hết: mặt đất đen trắng':
        'Far left: black-and-white land',
    'Giữ ánh đèn rọi':
        'Keep light painting',
    'Đèn, đèn xe hay người được rọi sáng chỉ có trong vài tấm. Kéo phải để giữ lại':
        'Lamps, car lights or a lit person are only in a few frames. Move right to keep them',
    'Liền mạch':
        'Continuous',
    'Vệt sáng đều từ đầu tới cuối.':
        'Even brightness from start to end.',
    'Sao chổi':
        'Comet',
    'Đuôi mờ, sáng dần về phía cuối vệt.':
        'A faint tail that gets brighter towards the end.',
    'Sáng ở giữa, tan dần ở hai đầu.':
        'Bright in the middle, fading out at both ends.',
    'Sao kéo đuôi':
        'Star with a tail',
    'Ngôi sao rõ ở cuối, kéo theo một vệt dịu.':
        'A clear star at the end with a soft trail behind it.',
    'Mỗi vệt là một chuỗi nét ngắn.':
        'Each trail is a row of short strokes.',
    'Cân trắng':
        'White balance',
    'Nhiệt độ màu trời':
        'Sky temperature',
    'Nền trời và vệt sao. Trái: xanh lạnh · Phải: vàng ấm':
        'Sky and trails. Left: cool blue · Right: warm yellow',
    'Lục – hồng trời':
        'Sky tint',
    'Nền trời và vệt sao. Trái: ngả lục · Phải: ngả hồng':
        'Sky and trails. Left: greener · Right: pinker',
    'Nhiệt độ màu đất':
        'Ground temperature',
    'Mức 0 là màu máy ảnh đã ghi. Trái: xanh lạnh · Phải: vàng ấm':
        '0 is the colour the camera recorded. Left: cool blue · Right: warm yellow',
    'Lục – hồng đất':
        'Ground tint',
    'Mức 0 là màu máy ảnh đã ghi. Trái: ngả lục · Phải: ngả hồng':
        '0 is the colour the camera recorded. Left: greener · Right: pinker',
    'Màu sao':
        'Star colour',
    'Trả màu thật của từng ngôi sao cho những vệt đã cháy trắng':
        'Gives trails that burnt out to white the real colour of their star back',
    'Đầu to':
        'Bigger heads',
    'Cuối vệt nở tròn như giọt nước, sao càng sáng càng to':
        'The end of a trail grows round like a drop, more so for brighter stars',
    'Thon vệt':
        'Thinner where faint',
    'Chỗ vệt mờ đi thì cũng nhỏ dần. Dùng cùng Đuôi sao chổi hoặc Thon hai đầu':
        'Where a trail fades it also gets thinner. Use it with Comet tail or Tapered ends',
    'Tối giản':
        'Minimal',
    'Chỉ giữ vệt của các sao sáng.':
        'Only the trails of bright stars.',
    'Nhiều ảnh chụp liên tục, máy đứng yên một hướng. App nối đường đi của các ngôi sao thành vệt dài.':
        'Many frames shot in a row with the camera fixed. The app joins the paths of the stars into long trails.',
    'Nối các ảnh Light theo giờ chụp, càng nhiều ảnh vệt càng dài. Dark và flat có thì dùng, không bắt buộc.':
        'Joins the Light frames in the order they were taken; more frames make longer trails. Darks and flats are used if present, but not required.',
    'Xoá vệt vệ tinh, máy bay':
        'Remove satellite and aircraft trails',
    'Vệt sao cần ít nhất 5 ảnh chụp liên tục.':
        'Star trails need at least 5 frames shot in a row.',
    'Thông tin của chuỗi ảnh. Vạch cam là ranh giới trời và đất: vệt sao chỉ nằm phía trên vạch.':
        'Facts about the series. The orange line is the border between sky and land: trails lie above it only.',
    'Chưa ghép vệt sao. Bấm "Chạy tất cả" trước.':
        'The star trails are not made yet. Click "Run all" first.',
    'Chưa có ảnh vệt sao':
        'No star trail image yet',
    '{n} ảnh trong {m:.0f} phút: vệt dài khoảng {d:.0f}°.':
        '{n} frames in {m:.0f} minutes: trails about {d:.0f}° long.',
    'Máy nghỉ khoảng {s:.1f} giây giữa hai ảnh.':
        'The camera paused about {s:.1f} s between frames.',
    'Nghỉ lâu như vậy vệt có thể bị đứt: lần sau tắt khử nhiễu phơi sáng lâu trong máy.':
        'Such long pauses can break the trails: next time turn off long-exposure noise reduction in the camera.',
    'Có {n} chỗ máy ngừng chụp lâu hơn, vệt hở ở đó.':
        'The camera stopped for longer in {n} places; the trails have gaps there.',
    'Đã xoá {n} vệt vệ tinh, máy bay.':
        '{n} satellite or aircraft trails removed.',
    'Vệt sao đã ghép, chưa chỉnh màu':
        'Star trails joined, colors not adjusted yet',
    'Kiểu vệt':
        'Trail style',
    'Tự chỉnh':
        'Custom',
    'Các thanh Vệt sao đang ở mức riêng của bạn.':
        'The Trails sliders are at your own settings.',
    'Dự án vệt sao đã cân màu theo sao lúc ghép; màu chỉnh ở trang Hoàn thiện.':
        'This star trail project was color-balanced on the stars while joining; adjust color on the Finish page.',
    'Chuỗi ảnh':
        'Series',
    'App tách các đoạn chụp liên tục: giữa hai đoạn có thể máy đã xoay hướng khác, ghép chung sẽ hỏng.':
        'The app separates the runs shot without a break: the camera may have been turned between two runs, and joining them would spoil the trails.',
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
    'Cạnh dài tối đa của bản JPG web. Mặc định giữ đúng 1600 px như trước.':
        'Maximum long edge of the web JPG. Default keeps 1600 px width as before.',
    'Định dạng':
        'Formats',
    'Giữ đủ 16-bit màu để chỉnh tiếp trong Photoshop, Lightroom':
        'Keeps full 16-bit color for further editing in Photoshop or Lightroom',
    'JPG gốc':
        'Full JPG',
    'Độ phân giải đầy đủ, dùng chất lượng JPG ở trên':
        'Full resolution, using the JPG quality above',
    'JPG web':
        'Web JPG',
    'Bản nhẹ để xem nhanh và chia sẻ, theo cỡ cạnh dài đã chọn':
        'Smaller file for quick viewing and sharing, at the chosen long edge',
    'Thư mục lưu':
        'Save folder',
    'Chọn thư mục…':
        'Choose folder…',
    'Chọn thư mục xuất ảnh':
        'Choose export folder',
    'Chọn ít nhất một định dạng để xuất.':
        'Select at least one format to export.',
    'Ước tính dung lượng sẽ hiện sau khi hoàn thiện ảnh.':
        'Estimated size appears after the image is finished.',
    'Ước tính: khoảng {p0} ({n} tệp)':
        'Estimate: about {p0} ({n} files)',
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
    'Các thanh của nhóm: {gname}':
        'Sliders for: {gname}',
    'Nhóm {gname}':
        '{gname} group',
    'Công thức':
        'Recipes',
    'Lưu hoặc áp dụng công thức chỉnh thanh trượt':
        'Save or apply slider adjustment recipes',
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
    'Tệp công thức bị hỏng, đã giữ nguyên tệp cũ ({p0}).':
        'Recipe file is damaged; the old file was kept ({p0}).',
    'Không lưu được công thức: {p0}':
        'Could not save recipe: {p0}',
    'Không tìm thấy công thức "{name}".':
        'Recipe "{name}" not found.',
    'Đánh dấu vết bụi trên ảnh để xoá khi xuất. Ảnh gốc không bị sửa.':
        'Mark dust spots on the image to remove on export. The original is never changed.',
    'Bấm lên vết bụi để xoá · lăn chuột để đổi cỡ':
        'Click a dust spot to remove it · scroll to change size',
    '{n} vết bụi · bấm lại vòng để bỏ':
        '{n} dust spots · click a circle to remove it',
    'Cỡ:':
        'Size:',
    'Cỡ vòng xoá bụi':
        'Dust circle size',
    'Xoá hết':
        'Clear all',
    'Bỏ mọi vòng xoá bụi đang đặt':
        'Remove all placed dust circles',
    'Báo cháy':
        'Clipping',
    'Tô đỏ điểm cháy sáng (≥254) và tô lam điểm chết đen (≤1) trên ảnh xem trước (phím J). Không ảnh hưởng ảnh xuất.':
        'Highlights blown pixels (>=254) in red and crushed blacks (<=1) in blue on the preview (J key). Does not affect exported files.',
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
    'Chuỗi ảnh chụp liên tục ghép thành video MP4 mượt':
        'A continuous sequence of frames turned into a smooth MP4 video',
    'Thư mục ảnh RAW (hoặc JPG/TIF) chụp liên tục. App tự khử nhấp nháy, hỗ trợ chuyển ngày/đêm (Holy Grail), vệt sao chổi và lia khung hình mượt ra video MP4.':
        'A folder of continuous RAW (or JPG/TIF) frames. The app deflickers, supports day-to-night transitions (Holy Grail), comet star trails, and smooth pan/zoom to MP4.',
    'Tự gom các ảnh chụp liên tục kể cả khi phơi sáng/ISO đổi dần (Holy Grail). Dark và flat có thì dùng, không bắt buộc.':
        'Automatically groups continuous frames even as exposure/ISO changes (Holy Grail). Darks and flats are used if present, but optional.',
    'Chuỗi ảnh JPG/TIF: {n} tấm.':
        'JPG/TIF sequence: {n} frames.',
    'Ảnh đầu tiên: {p0}':
        'First frame: {p0}',
    'Timelapse cần ít nhất 5 ảnh chụp liên tục.':
        'Timelapse needs at least 5 continuous frames.',
    'Timelapse thường':
        'Standard timelapse',
    'Mỗi khung giữ nguyên sao thành điểm tròn, trôi mượt theo thời gian.':
        'Each frame keeps crisp round stars gliding smoothly over time.',
    'Vệt sao mọc dần':
        'Growing star trails',
    'Các ngôi sao vẽ thành vệt dài dần từ khung đầu tới khung cuối. Mặt đất giữ nguyên.':
        'Stars draw lengthening trails from the first frame to the last. The land stays sharp.',
    'Mỗi ngôi sao kéo theo một vệt ngắn mờ dần phía sau. Mặt đất giữ nguyên.':
        'Each star leaves a short fading tail behind it. The land stays sharp.',
    'Chuyển động':
        'Motion',
    'Độ dài đuôi sao':
        'Trail length',
    'Số khung hình của đuôi sao chổi':
        'Tail length in frames',
    'Độ sáng vệt sao':
        'Trail brightness',
    'Mờ dần vệt cũ':
        'Fade old trails',
    'Chỉ cho kiểu mọc dần: kéo phải để vệt cũ phai bớt':
        'Growing mode only: move right so older trails fade softly',
    'Phóng to / thu nhỏ':
        'Zoom',
    'Phải: phóng dần vào · Trái: thu dần ra':
        'Right: slow zoom in · Left: slow zoom out',
    'Lia ngang':
        'Pan horizontal',
    'Phải: lia sang phải · Trái: lia sang trái':
        'Right: pan right · Left: pan left',
    'Lia dọc':
        'Pan vertical',
    'Phải: lia xuống · Trái: lia lên':
        'Right: pan down · Left: pan up',
    'Độ mượt tăng tốc':
        'Easing',
    '0: đều tay · 100: bắt đầu và kết thúc chậm dần':
        '0: constant speed · 100: ease in and out',
    'Nhấp nháy':
        'Deflicker',
    'Khử nhấp nháy':
        'Deflicker strength',
    'Làm phẳng dao động sáng giữa các khung liên tiếp':
        'Smooths brightness flicker between consecutive frames',
    'Độ mượt đường sáng':
        'Smoothing',
    'Càng cao càng mượt, càng ít bám dao động nhanh':
        'Higher is smoother and tracks slower changes only',
    'Khử bước nhảy sáng':
        'Holy Grail leveling',
    'Tự cân các bước đổi phơi sáng / ISO (Holy Grail)':
        'Levels exposure / ISO jumps automatically (Holy Grail)',
    'Ổn định cân trắng':
        'White balance deflicker',
    'Giảm nhấp nháy màu bầu trời giữa các khung':
        'Reduces sky color flicker between frames',
    'Trái hết: trời đen trắng':
        'Far left: black-and-white sky',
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
    'Bỏ những khung sương ập vào che kín trời rồi tan ngay, làm video nháy một cái. Mây ra vào dưới thung lũng và đoạn sương dài vẫn giữ. Khung sáng vọt lên vì chớp hay đèn pha cũng bị bỏ.':
        'Leaves out frames where fog closes over the whole sky and is gone again, which makes the video flash. Clouds coming and going in the valley and long foggy stretches stay. Frames lit up by lightning or headlights are left out too.',
    'Bỏ đèn rọi vào cảnh':
        'Remove lamps lighting the scene',
    'Đèn pin, đèn xe rọi vào cỏ cây vài khung làm video nháy. Chỗ bị sáng, cả luồng đèn hắt từ đất lên trời, được thay bằng chính chỗ đó ở khung gần nhất. Vệt sao không dính đèn.':
        'A torch or a car lighting grass and trees for a few frames makes the video flash. What it lit, the beam it throws from the land into the sky too, is replaced by the same spot in the nearest frame. Star trails do not pick up the lamp.',
    'Đang tìm khung bị đèn rọi, mất vài giây…':
        'Looking for frames with a lamp, a few seconds…',
    'Đã sửa {n} khung bị đèn rọi.':
        'Mended {n} frames with a lamp on the land.',
    'Bộ ảnh này không có khung nào bị đèn rọi vào cảnh.':
        'No frame of this set has a lamp lighting the scene.',
    'Bộ ảnh này không có khung nào bị sương trùm kín.':
        'No frame of this set is fogged in.',
    'Đã bỏ {n} khung: {p0}.':
        'Left out {n} frames: {p0}.',
    'Có {n} khung bị sương trùm kín: {p0}.':
        '{n} frames are fogged in: {p0}.',
    'bỏ bằng tay, không vào video':
        'taken out by hand, not in the video',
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
    'Khung đang xem không vào video. Bấm lần nữa để dùng lại.':
        'The frame on screen does not go into the video. Click again to use it.',
    'Khi đang xem nửa đầu: bỏ từ khung đầu tới khung này. Nửa sau: bỏ từ khung này tới hết.':
        'In the first half: leaves out everything up to this frame. In the second half: everything from this frame on.',
    'Video cần ít nhất 2 khung: không bỏ thêm được.':
        'A video needs at least 2 frames: no more can be left out.',
    'sương, không vào video':
        'fog, not in the video',
    'Bám lõi Ngân Hà':
        'Follow the Milky Way core',
    'App định vị vài khung theo sao rồi tính đường đi của lõi Ngân Hà, khung hình đi theo để lõi luôn ở giữa.':
        'The app plate-solves a few frames, works out where the Milky Way core goes, and moves the picture with it so the core stays in the middle.',
    'Phóng gần khi bám':
        'Zoom while following',
    'Càng gần thì khung hình càng có chỗ để đi theo lõi':
        'The closer it is, the more room the picture has to follow the core',
    'Đang tìm lõi Ngân Hà theo sao, mất vài giây…':
        'Finding the Milky Way core from the stars, a few seconds…',
    'Độ bão hoà của dải': 'Saturation of the band',
    'Phải: đậm màu riêng của dải · Trái hết: xám': 'Right: deepens its own colors · Far left: gray',
    'Chỗ sáng là vùng các thanh Ngân Hà chỉnh tới. Vùng này trôi theo trời ở từng khung.':
        'The bright part is what the Milky Way sliders reach. It drifts with the sky from frame to frame.',
    'Chưa chỉnh riêng được: {p0}.': 'Cannot be adjusted on its own: {p0}.',
    'Đang tìm Dải Ngân Hà theo sao, lần đầu mất khoảng nửa phút…': 'Finding the Milky Way by the stars. The first time takes about half a minute…',
    'Chưa bám được: {p0}.':
        'Not following: {p0}.',
    'Nối nhiều đêm':
        'Join several nights',
    'Mỗi đêm là một dự án timelapse đã chạy xong bước Hoàn thiện, giữ màu đã chỉnh ở dự án đó. Chuyển động và khung hình lấy theo dự án này.':
        'Each night is a timelapse project that has finished its Finish step and keeps the colors set there. Motion and framing come from this project.',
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
    'Phát đêm này sớm hơn':
        'Play this night earlier',
    'Phát đêm này muộn hơn':
        'Play this night later',
    'Bỏ đêm này khỏi video. Dự án của nó giữ nguyên.':
        'Takes this night out of the video. Its project stays as it is.',
    'Chuyển cảnh (khung):':
        'Dissolve (frames):',
    'Số khung chuyển cảnh giữa hai đêm':
        'Frames of the dissolve between two nights',
    'Hai đêm hoà vào nhau trong chừng này khung. 0: cắt thẳng. Nhiều nhất một phần ba đêm ngắn nhất.':
        'Two nights blend into each other over this many frames. 0: a straight cut. At most a third of the shortest night.',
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
    'Tạo dự án timelapse mới dùng lại đúng bộ ảnh gốc của dự án vệt sao này.':
        'Creates a new timelapse project reusing the exact source frames of this star trail project.',
    'Chọn nơi lưu dự án Timelapse':
        'Choose folder for Timelapse project',
    'Phát hiện bộ ảnh có thay đổi phơi sáng / ISO (Holy Grail). Kéo "Khử bước nhảy sáng" để cân mượt.':
        'Exposure / ISO changes detected (Holy Grail). Raise "Holy Grail leveling" to smooth the steps.',
    '▶ Phát':
        '▶ Play',
    '⏸ Dừng':
        '⏸ Pause',
    'Phát / tạm dừng xem trước chuỗi khung timelapse':
        'Play / pause timelapse preview',
    'Vị trí khung timelapse':
        'Timelapse frame position',
    'Mốc chỉnh màu trước':
        'Previous color keyframe',
    '+ Mốc':
        '+ Key',
    'Xoá mốc':
        'Remove key',
    'Lưu các thanh màu hiện tại làm mốc Holy Grail tại khung này. Đã có mốc thì kéo thanh màu ở khung khác sẽ tự thêm mốc ở khung đó.':
        'Save current color sliders as a Holy Grail keyframe at this frame. Once there are keyframes, moving a color slider on another frame adds one there.',
    'Mốc chỉnh màu tiếp theo':
        'Next color keyframe',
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
    'Lưu thêm từng khung hình JPG đã chỉnh trong thư mục con để dựng lại bằng phần mềm khác.':
        'Also saves each graded JPG frame in a subfolder for other video editors.',
    'Chưa tìm thấy FFmpeg trên máy: cần cài FFmpeg để xuất file MP4.':
        'FFmpeg was not found on this computer: install FFmpeg to export MP4 video.',
    'Mở video':
        'Open video',
    'Ước tính dung lượng sẽ hiện sau khi chuẩn bị timelapse.':
        'Estimated size appears after the timelapse is prepared.',
    '{a} đến {b}':
        '{a} to {b}',
    '{w}×{h} · {n} khung · khoảng {dur:.1f} giây · ước tính {sz}':
        '{w}×{h} · {n} frames · about {dur:.1f} s · est. {sz}',
    'Xuất video MP4 (H.264) sẵn sàng chia sẻ, có thể giữ thêm chuỗi ảnh đã chỉnh.':
        'Exports a shareable MP4 (H.264) video, optionally keeping the graded image sequence.',
    'Xem trước video':
        'Video preview',
    'Chưa xuất video':
        'No video exported yet',
    'Giữ tiền cảnh': 'Keep the foreground',
    'Đất lấy từ các ảnh ghép không theo sao nên giữ nét. Có model AI thì app tô sẵn vùng đất, bạn sửa lại bằng Cọ hoặc Tẩy.':
        'The land comes from frames stacked without following the stars, so it stays sharp. With an AI model the app paints the land for you; correct it with Brush or Eraser.',
    'Cỡ cọ': 'Brush size',
    'Phím [ và ] cũng đổi cỡ cọ': 'The [ and ] keys change it as well',
    'Xoá hết': 'Clear all',
    'Xoá mọi nét đã tô. Hoàn tác được.': 'Remove every stroke. You can undo it.',
    'Xem sáng hơn': 'Brighter view',
    'Chỉ để nhìn rõ mép đất lúc tô. Ảnh của bạn không bị đổi.':
        'Only to see the edge of the land while painting. Your picture is not changed.',
    'Cọ': 'Brush',
    'Tẩy': 'Eraser',
    'Tô thêm vùng đất': 'Paint more land',
    'Xoá chỗ tô nhầm': 'Erase what should not be painted',
    'Xem và tải…': 'See and get…',
    'Mở danh sách model AI': 'Open the list of AI models',
    'AI tô đất': 'Paint land with AI',
    'AI tô lại': 'Paint again with AI',
    'AI tìm bầu trời rồi tô phần còn lại': 'AI finds the sky and paints the rest',
    'Thay mọi nét đã tô. Hoàn tác được.': 'Replaces everything painted. Can be undone.',
    'Có model AI thì app tô sẵn phần đất. Tải một lần, {p0}.': 'With an AI model the app paints the land for you. One download, {p0}.',
    'AI đang tìm mép trời, vài giây…': 'AI is finding where the sky ends, a few seconds…',
    'AI tô phần không phải trời. Chỗ nào lem thì sửa bằng Cọ hoặc Tẩy.':
        'AI painted what is not sky. Touch it up with Brush or Eraser.',
    'AI không thấy đất trong ảnh này. Có đất thì tô bằng Cọ.':
        'AI sees no land in this picture. If there is some, paint it with the brush.',
    'AI không tìm ra bầu trời trong ảnh này. Tô đất bằng Cọ.': 'AI found no sky in this picture. Paint the land with the brush.',
    'Đang tải model. {p0}': 'Downloading the model. {p0}',
    'Model AI tải thêm': 'AI models',
    'Model AI tải thêm…': 'AI models…',
    'Tô sẵn vùng đất khi bạn tích "Giữ tiền cảnh": nó tìm bầu trời, phần còn lại là đất. Bạn sửa lại bằng Cọ hoặc Tẩy. Cây trơ cành thì nó lấy cả tán, gồm cả trời giữa các cành. Nút "Khoanh cả vật": bấm một cái là nó tô cả cây, cái lều hay tinh vân. Timelapse và vệt sao cũng nhờ nó tìm mép đất.':
        'Paints the land when you tick "Keep the foreground": it finds the sky, the rest is land. Correct it with Brush or Eraser. Of a bare tree it takes the whole crown, with the sky between the branches. "Whole object": click a tree, a tent or a nebula once and it paints all of it. Timelapse and star trails use it for the edge of the land too.',
    'Model chạy ngay trên máy bạn, ảnh không gửi đi đâu. Không tải thì app vẫn đủ dùng.':
        'A model runs on your computer; your pictures are sent nowhere. The app is complete without one.',
    'Không dùng được cho ảnh bán hay chụp thuê.': 'Not for pictures you sell or are paid for.',
    'Của {by}, giấy phép {licence}. {link}': 'By {by}, {licence} licence. {link}',
    'Tải': 'Download',
    'Trang của model': 'Page of the model',
    'Tiến độ tải {p0}': 'Download of {p0}',
    'Tải {p0}, {p1}': 'Download {p0}, {p1}',
    'Xoá khỏi máy': 'Remove from this computer',
    'Đã có trên máy, dùng được ngay.': 'On this computer, ready to use.',
    'Đã tải {p0} / {p1}, phần này được giữ.': '{p0} of {p1} fetched and kept.',
    'Không xoá được: {e}': 'Could not remove it: {e}',
    'Model AI chạy bị lỗi: {e}': 'The AI model failed: {e}',
    'Không tích: cả ảnh được chỉnh như bầu trời.': 'Not ticked: the whole picture is edited as sky.',
    'Không tích: cả ảnh ghép theo sao, không tách và không dán gì. Đất trong khung sẽ hơi nhoè.':
        'Not ticked: the whole picture follows the stars, nothing is cut out or pasted in. Land in the frame turns slightly soft.',
    'Không có ảnh xem trước để tô. Bỏ tích để chạy.': 'There is no preview picture to paint on. Untick the box to run.',
    'Tô kín phần đất cần giữ lên ảnh. Lăn chuột để phóng to, giữ chuột phải để kéo ảnh. Tô xong mới chạy được.':
        'Paint over all the land to keep. Wheel zooms, hold the right button to move the picture. The project runs once this is done.',
    'Đã tô gần hết ảnh, không còn trời để ghép. Tẩy bớt phần trời.':
        'Almost the whole picture is painted, no sky is left. Erase the sky part.',
    'Đã tô {p0:.0f} % ảnh. Phần này có thanh trượt riêng ở trang Hoàn thiện.':
        '{p0:.0f} % of the picture painted. This part has its own sliders on the Finish page.',
    'Đã tô {p0:.0f} % ảnh. Phần này ghép riêng cho nét, phần còn lại ghép theo sao.':
        '{p0:.0f} % of the picture painted. This part is stacked on its own and stays sharp, the rest follows the stars.',
    'Màu giữ đúng như máy chụp hoặc như file gốc. Muốn đổi màu thì chỉnh ở trang Hoàn thiện.':
        'Colors are kept as shot, or as in the original file. To change them, use the Finish page.',
    'Chọn phần đất cần giữ nét khi ghép.': 'Choose the land to keep sharp in the stack.',
    'Dự án này làm theo cách cũ: app tự đoán vùng đất, tự cân màu và kéo sáng. Bấm nút dưới để ghép lại theo cách mới: chỉ giữ vùng bạn tô, độ sáng đúng như máy chụp.':
        'This project was made the older way: the app guessed the land, balanced the colors and brightened the picture. The button below stacks it the new way: only the land you paint is kept, brightness is as shot.',
    'Lưu và ghép lại': 'Save and stack again',
    'Tô vùng đất cần giữ': 'Paint the land to keep',
    'Ảnh đã ghép, chưa chỉnh gì': 'The stacked picture, not edited',
    'Đã tích "Giữ tiền cảnh" nhưng chưa tô xong vùng đất. Tô lên ảnh, hoặc bỏ tích, rồi bấm lại.':
        '"Keep the foreground" is ticked but the land is not painted yet. Paint it on the picture, or untick the box, then try again.',
    'Nhiều ảnh góc rộng cùng một hướng, stack cho sạch nhiễu':
        'Many wide-angle frames of one direction, stacked to take the noise off',
    'Thư mục ảnh chụp Dải Ngân Hà bằng ống góc rộng, tất cả cùng một hướng. App stack theo sao để giảm nhiễu.':
        'A folder of wide-angle frames of the Milky Way, all in one direction. The app stacks them on the stars to reduce noise.',
    'Nhiều khung khác hướng ghép thành một ảnh rộng':
        'Frames of different directions, stitched into one wide picture',
    'Thư mục ảnh RAW chụp nhiều khung cạnh nhau, máy trên chân cố định và xoay dần. App ghép các khung thành một ảnh rộng.':
        'A folder of RAW frames side by side, taken from a fixed tripod that was turned step by step. The app stitches them into one wide picture.',
    'Pano Ngân Hà': 'Milky Way panorama',
    'Ống góc rộng, xoay máy sau mỗi tấm. Có mặt đất cũng được': 'A wide lens, the camera turned after each frame. Land in the picture is fine',
    'Mosaic deep-sky': 'Deep-sky mosaic',
    'Ống dài hoặc kính thiên văn, mỗi ô trời chụp nhiều tấm': 'A long lens or a telescope, with many frames of each field',
    'Thư mục ảnh chụp nhiều ô trời cạnh nhau, mỗi ô nhiều tấm. App stack từng ô rồi ghép thành một ảnh lớn.':
        'A folder of frames that cover several fields of sky side by side, with many frames of each. The app stacks each field, then joins them into one large image.',
    'Các khung này chụp nhiều hướng. Muốn ghép chúng thành một ảnh rộng thì chọn Pano / Mosaic.':
        'These frames point in several directions. To stitch them into one wide picture, choose Pano / Mosaic.',
    'Cho các ảnh chụp góc rộng, cùng một hướng. App stack theo sao. Có đất muốn giữ nét thì tích "Giữ tiền cảnh".':
        'For wide-angle frames shot in the same direction. The app stacks them on the stars. To keep the land sharp, tick "Keep the foreground".',
    'Đường cong':
        'Curve',
    'Về thẳng':
        'Straighten',
    'Bỏ mọi điểm của đường đang chọn':
        'Remove every point of the chosen curve',
    'Bấm: thêm điểm · Kéo: chỉnh · Nhấp đúp: bỏ điểm\nTrái là chỗ tối, phải là chỗ sáng. Kéo lên thì sáng hơn':
        'Click: add a point · Drag: adjust · Double-click: remove it\nLeft is dark, right is bright. Up is brighter',
    'Kênh {p0}, {n} điểm.':
        'Channel {p0}, {n} points.',
    'Bấm để thêm điểm, kéo để chỉnh, nhấp đúp để bỏ':
        'Click to add a point, drag to adjust, double-click to remove',
    'Cả ba kênh màu cùng lúc':
        'All three colour channels at once',
    'Vào {p0} · Ra {p1}':
        'In {p0} · Out {p1}',
    'Đường cong chỉ cho: {name}':
        'A curve only for: {name}',
    'Chỉ kênh {p0}. Kéo lên: thêm màu này':
        'Only the {p0} channel. Up: more of this colour',
    'Chấm điểm trung tính':
        'Pick a neutral point',
    'Bấm vào chỗ trong ảnh đáng ra phải xám hoặc trắng: đá, mây, tuyết.\nApp đặt hai thanh Nhiệt độ màu và Cân lục – hồng để chỗ đó hết ám màu':
        'Click a place that should be grey or white: rock, cloud, snow.\nThe app sets Temperature and Tint so that the colour cast there is gone',
    'Đã cân theo điểm vừa chấm. Ctrl+Z để trở lại.':
        'Balanced to the point you picked. Ctrl+Z to go back.',
    'Chỗ này ám màu quá mạnh, hai thanh đã kéo hết mức. Thử chấm chỗ khác.':
        'The cast here is too strong, both sliders are at their end. Try another place.',
    'Kéo phải để thấy chi tiết ở chỗ tối':
        'Right brings out detail in the dark parts',
    'Bấm vào chỗ đáng ra phải xám hoặc trắng. Esc để thôi.':
        'Click a place that should be grey or white. Esc to cancel.',
    'Chỗ này quá tối, không có màu để cân. Chọn chỗ sáng hơn.':
        'Too dark here, there is no colour to balance. Pick a brighter place.',
    'Góc nhìn ngang':
        'Horizontal field of view',
    'Góc nhìn dọc':
        'Vertical field of view',
    'Nét đứt cam: chỗ cao 0 độ':
        'Dashed orange line: altitude 0',
    'Vẽ mép từng tấm và số cuối của tên tệp. Bấm một dòng trong bảng bên dưới để tô nổi tấm đó':
        'Draws the edge of every photo and the last digits of its file name. Click a row in the table below to highlight that photo',
    'Góc nhìn':
        'View',
    'Bỏ mọi mức nghiêng và cong đã chỉnh tay':
        'Remove the tilt and bend set by hand',
    'Nhìn lại vào giữa phần đã chụp':
        'Look at the middle of what was shot again',
    'Khung lớn nhất không có góc trống':
        'The largest frame with no empty corners',
    'Mọi chỗ đã chụp, góc trống để đen':
        'Everything that was shot, empty corners stay black',
    'Khung bạn tự kéo và đặt cỡ, chỗ không có ảnh để đen':
        'A frame you drag and size yourself, black where nothing was shot',
    'Rộng × cao':
        'Width × height',
    'Khi xem':
        'While viewing',
    'Viền từng tấm':
        'Photo outlines',
    'Chỉ để dễ canh khung. Ảnh xuất ra không đổi.':
        'Only to help with framing. The exported picture does not change.',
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
    'Phóng đại chênh lệch màu để tìm chỗ loang, vệt ghép, góc ám màu (phím L). Chỗ xám là đúng màu chung của ảnh. Không ảnh hưởng ảnh xuất.':
        'Exaggerates colour differences to find patches, seams and tinted corners (L key). Grey means the usual colour of the picture. The exported picture is not affected.',
    'Cân màu giữa các tấm':
        'Match colour between photos',
    'Cân theo chân trời': 'Level along the horizon',
    'Cân theo chân trời…': 'Level along the horizon…',
    'Bấm vài điểm dọc chân trời trên ảnh, pano tự thẳng lại. Phím G':
        'Click a few points along the horizon in the picture and the panorama levels itself. Key G',
    'Lớp cho Photoshop': 'Layers for Photoshop',
    'Trời và tiền cảnh thành hai ảnh riêng': 'Sky and foreground as two pictures',
    'Hai tệp TIF nằm khít lên ảnh chính. Trời ghép theo sao, tiền cảnh ghép theo mặt đất.':
        'Two TIF files that lie exactly on the main picture. The sky is joined by the stars, the foreground by the ground.',
    'Từng tấm thành lớp': 'Every photo as a layer',
    'Mỗi tấm gốc một tệp TIF, đã uốn vào đúng chỗ trong pano, phần còn lại trong suốt.':
        'One TIF file for each photo, already bent into its place in the panorama, the rest transparent.',
    'Chỗ trống trong suốt': 'Transparent empty areas',
    'Góc không có ảnh thành trong suốt thay vì đen, ở tệp TIF 16-bit và hai ảnh riêng.':
        'Corners without a picture become transparent instead of black, in the 16-bit TIF and the two separate pictures.',
    'Các lớp giữ màu máy chụp, chưa có chỉnh sửa ở trang Hoàn thiện.':
        "The layers keep the camera's colors, without the edits of the Finish page.",
    '{p0}: {p1} tấm': '{p0}: {p1} photos',
    'Bật khi pano loang màu hoặc thấy vệt ghép, vì trời đổi sáng trong lúc chụp. Màu chung của cả pano giữ nguyên.':
        'Turn on when the panorama has colour patches or visible seams because the sky changed while you were shooting. The overall colour stays the same.',
    'Kéo ngay trên ảnh để xoay. Giữ Shift hoặc nút phải để nghiêng. Lăn chuột để phóng. Bấm một chỗ để biết nó thuộc tấm nào.':
        'Drag on the picture to turn. Hold Shift or the right button to tilt. Scroll to zoom. Click a place to see which photo it comes from.',
    'Cỡ sao': 'Star size',
    'Sai số tính bằng phút cung, càng nhỏ càng khớp. Cỡ sao tính bằng điểm ảnh của ảnh gốc, càng nhỏ càng nét.':
        'The error is in arcminutes; smaller is better. Star size is in pixels of the original photo; smaller is sharper.',
    ' Các điểm bấm trên chân trời lệch nhau {p0:.1f}°.':
        ' The points clicked on the horizon are {p0:.1f}° apart in height.',
    'Tấm trước ở chỗ này': 'Previous photo at this place',
    'Tấm sau ở chỗ này': 'Next photo at this place',
    'Mở tấm này': 'Open photo',
    'Xem riêng tấm này, tô phần muốn giữ hoặc bỏ': 'See this photo alone and paint what to keep or drop',
    'Bỏ tấm này': 'Leave out',
    'Không dùng tấm này, trừ chỗ không còn tấm nào khác. Bấm lại để dùng.':
        'Do not use this photo, except where there is no other. Click again to use it.',
    'Cỡ cọ. Phím [ và ] cũng đổi cỡ cọ': 'Brush size. The keys [ and ] change it too',
    'Xong': 'Done',
    'Bỏ mọi điểm đã bấm': 'Remove all points',
    'Đang vẽ từ ảnh gốc…': 'Drawing from the original photos…',
    'Bỏ': 'Drop',
    'Giữ': 'Keep',
    'Tô đỏ: chỗ này lấy từ tấm khác. Dùng cho máy bay, đèn xe, người đi qua':
        'Paints red: other photos are used here. For planes, headlights, people walking by',
    'Tô xanh: chỗ này chỉ lấy từ tấm này': 'Paints blue: only this photo is used here',
    'Xoá nét đã tô': 'Erases what was painted',
    'đã tô': 'painted',
    'Dùng lại': 'Use again',
    'Bấm vài điểm dọc chân trời, càng cách xa nhau càng chuẩn. Bấm lại điểm cũ để bỏ.':
        'Click a few points along the horizon, the farther apart the better. Click a point again to remove it.',
    '{p0}: màu máy chụp, chưa chỉnh. Giữ chuột phải để kéo ảnh.':
        "{p0}: the camera's colors, not edited. Hold the right button to move the photo.",
    'Các điểm này không nằm trên một chân trời. Chưa đổi gì.':
        'These points do not lie on one horizon. Nothing was changed.',
    'tấm {p0} trong {p1} tấm ở chỗ này': 'photo {p0} of {p1} at this place',
    'sao to gấp {p0:.1f} lần tấm khác': 'stars {p0:.1f}× as large as in other photos',
    'Đã có {p0} điểm. Cần ít nhất 2.': '{p0} point set. At least 2 are needed.',
    'Đã có {p0} điểm. Bấm Áp dụng để cân.': '{p0} points set. Click Apply to level.',
    'mềm': 'soft',
    'Tấm bị mềm hoặc rung, sao to hơn hẳn: {p0}. Bấm vào dòng đó để mở xem hoặc bỏ.':
        'Soft or shaken photos, with much larger stars: {p0}. Click that row to open it or leave it out.',
    'Độ sáng vật':
        'Object brightness',
    'Chỉ vật đang chọn. Đơn vị EV: +1 là sáng gấp đôi. Nền trời quanh vật và sao giữ nguyên':
        'Only the chosen object. In EV: +1 is twice as bright. The sky around it and the stars stay as they are',
    'Độ bão hoà vật':
        'Object saturation',
    'Trái hết: vật đen trắng':
        'All the way left: the object in black and white',
    'Nhiệt độ màu vật':
        'Object temperature',
    'Chi tiết vật':
        'Object detail',
    'Phải: rõ vân khí, dải bụi, nhánh xoắn · Trái: mềm hơn':
        'Right: clearer gas, dust lanes and spiral arms · Left: softer',
    'Mép mềm':
        'Soft edge',
    'Phải: chỗ chỉnh tan dần ra xung quanh · Trái: sát mép vùng đã tô':
        'Right: the change fades into the surroundings · Left: close to the edge of what you painted',
    'Bỏ mọi chỗ bạn đã sửa. Hoàn tác được.':
        'Drop everything you changed. Can be undone.',
    'Sửa vùng đất…':
        'Correct the land…',
    'App lấy nhầm trời thành đất, hay sót mái nhà, cành cây? Tô lại ngay trên ảnh, không phải chạy lại.':
        'Did the app take sky for land, or miss a roof or a branch? Paint it right on the picture, no need to run again.',
    'Vùng đất đang theo chỗ bạn đã tô.':
        'The land follows what you painted.',
    'Các vật chỉnh riêng':
        'Objects adjusted on their own',
    'Chọn theo tên':
        'Choose by name',
    'Tên các tinh vân, thiên hà có trong ảnh, tra theo toạ độ. App khoanh sẵn, bạn sửa lại rồi bấm Áp dụng.':
        'Names of the nebulae and galaxies in the picture, found by its coordinates. The app outlines the one you pick, you correct it and press Apply.',
    'Tô trên ảnh…':
        'Paint on the picture…',
    'Tô vật bằng cọ, hoặc bấm một cái cho AI khoanh':
        'Paint the object with the brush, or click it once and let the AI outline it',
    'Về vùng app tìm':
        'Back to what the app found',
    'Sửa vùng…':
        'Edit area…',
    'Tô thêm hoặc tẩy bớt vùng của vật này':
        'Paint more of this object, or erase some',
    'Không chỉnh riêng vật này nữa. Hoàn tác được.':
        'Stop adjusting this object on its own. Can be undone.',
    'Vòng tròn theo cỡ của {name} trong danh mục. Sửa bằng Cọ, Tẩy cho sát vật.':
        'A circle the size the catalog gives for {name}. Shape it with Brush and Eraser.',
    'Phần tô màu là đất. Cọ: thêm đất · Tẩy: trả lại cho trời · Giữ chuột phải để dời ảnh':
        'The colored part is land. Brush: more land · Eraser: back to sky · Hold the right button to move the picture',
    'Tô lên vật muốn chỉnh riêng · Giữ chuột phải để dời ảnh':
        'Paint over the object you want to adjust · Hold the right button to move the picture',
    'Ảnh xem trước chưa mở xong':
        'The preview is not open yet',
    'Ảnh chưa định vị theo sao nên chưa tra được tên':
        'The picture was not plate solved, so names cannot be looked up',
    'Không có vật nào đủ lớn trong danh mục':
        'Nothing large enough in the catalog',
    'Vật {n}':
        'Object {n}',
    'Vật':
        'Object',
    'Chỉnh riêng từng tinh vân, thiên hà. Phần còn lại của ảnh giữ nguyên.':
        'Adjust a single nebula or galaxy. The rest of the picture stays as it is.',
    'Khoanh cả vật':
        'Whole object',
    'Bấm một cái lên cây, lều, tinh vân… là AI tô cả vật đó. Đang cầm Tẩy thì xoá cả vật.':
        'Click a tree, a tent, a nebula… once and the AI paints all of it. With the eraser it wipes all of it.',
    'AI khoanh rộng quá: lấy vật nhỏ hơn ở chỗ vừa bấm':
        'The AI took too much: take the smaller object at that point',
    'AI khoanh hẹp quá: lấy vật lớn hơn ở chỗ vừa bấm':
        'The AI took too little: take the larger object at that point',
    'AI đang khoanh vật, vài giây…':
        'The AI is outlining the object, a few seconds…',
    'Nhỏ hơn':
        'Smaller',
    'Lớn hơn':
        'Larger',
    'Bấm lên vật cần khoanh. Kéo để dời ảnh.':
        'Click the object to outline. Drag to move the picture.',
    'Chưa đúng cỡ thì bấm Nhỏ hơn hoặc Lớn hơn. Chỗ lem thì sửa bằng Cọ, Tẩy.':
        'Wrong size? Press Smaller or Larger. Fix the edges with Brush and Eraser.',
    'Chỗ nào lem thì sửa bằng Cọ, Tẩy.':
        'Fix the edges with Brush and Eraser.',
    'AI không khoanh được vật ở đây. Tô bằng Cọ.':
        'The AI could not outline anything here. Paint it with the brush.',
}


ENGINE = {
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
    '   Ha theo bản đồ hydro: ảnh khớp {p1:.0f} %': '   Ha by the map of hydrogen: the picture agrees {p1:.0f} %',
    '   bản đồ hydro: bỏ qua ({e})': '   map of hydrogen: skipped ({e})',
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
}
