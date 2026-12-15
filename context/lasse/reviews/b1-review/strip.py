import sys
b=open(sys.argv[1],'rb').read()
if b.startswith(b'<cursor_untrusted'):
    i=b.index(b'>\n\n')+3
    j=b.rindex(b'\n\n</cursor_untrusted')
    b=b[i:j]
open(sys.argv[2],'wb').write(b)
