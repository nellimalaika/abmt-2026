# add_morph.py in.pptx out.pptx [dur_ms=1500] [skip_first=1]  (from the uebungsstunde-slides style guide)
import sys, zipfile, re
src, dst = sys.argv[1], sys.argv[2]
dur = sys.argv[3] if len(sys.argv) > 3 else '1500'
skip = (sys.argv[4] if len(sys.argv) > 4 else '1') == '1'
MORPH = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
         'xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main"><mc:Choice Requires="p159">'
         '<p:transition spd="slow" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" p14:dur="%s">'
         '<p159:morph option="byObject"/></p:transition></mc:Choice><mc:Fallback><p:transition spd="slow"><p:fade/></p:transition>'
         '</mc:Fallback></mc:AlternateContent>') % dur
zi = zipfile.ZipFile(src); zo = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in zi.infolist():
    if it.filename.endswith('/'):
        continue  # folder entries break cloud opening
    data = zi.read(it.filename)
    m = re.fullmatch(r'ppt/slides/slide(\d+)\.xml', it.filename)
    if m and not (skip and m.group(1) == '1'):
        t = data.decode('utf8')
        t = re.sub(r'<p:transition.*?</p:transition>|<p:transition[^>]*/>', '', t, flags=re.S)
        t = t.replace('</p:clrMapOvr>', '</p:clrMapOvr>' + MORPH, 1)
        data = t.encode('utf8')
    zo.writestr(it, data)
zo.close()
print("morph added to", dst)
