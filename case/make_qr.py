# GeoCoro: ケースに貼る QR コードのデータを作る
#   python3 make_qr.py http://geocoro.local:7000/
# → qr_data.scad (OpenSCAD 用) と qr.png を出力。ボード名を変えた場合はURLを変えて作り直す
import sys, qrcode
url = sys.argv[1] if len(sys.argv) > 1 else "http://geocoro.local:7000/"
q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0)
q.add_data(url); q.make(fit=True)
m = q.get_matrix()
n = len(m)
rows = ",\n".join('  "' + "".join("1" if v else "0" for v in r) + '"' for r in m)
open("qr_data.scad", "w").write(f'// {url}  (version {q.version}, {n}x{n})\nqr_url = "{url}";\nqr_n = {n};\nqr = [\n{rows}\n];\n')
q2 = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=4, box_size=20)
q2.add_data(url); q2.make(fit=True); q2.make_image().save("qr.png")
print(f"{url}: version {q.version}, {n}x{n}")
