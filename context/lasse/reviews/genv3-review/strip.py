import sys,re
s=open(sys.argv[1],'rb').read()
s=re.sub(rb'^<cursor_untrusted_data_\w+[^>]*>\n\n',b'',s,count=1)
s=re.sub(rb'\n\n</cursor_untrusted_data_\w+>\n?$',b'',s,count=1)
open(sys.argv[2],'wb').write(s)
