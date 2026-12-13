import fitz
s=fitz.open("lab_input.pdf")
page=s[0]
c=page.get_contents()
assert len(c)==3 and b'hebo' in s.xref_stream(c[-1])
page.set_contents(c[0])
b=fitz.open('report/title.pdf')
page.show_pdf_page(fitz.Rect(65.2,62,531.2,94),b,0)
p=s[4]
idx=p.get_contents()[0]
st=s.xref_stream(idx)
assert b'(2)-419(Jazzy)82(.)' in st
s.update_stream(idx,st.replace(b'(2)-419(Jazzy)82(.)',b'(2.)'))
p.set_contents(idx)
b=fitz.open('report/lower.pdf')
p.show_pdf_page(fitz.Rect(65.2,461,530.2,781),b,0)
s.save("report/lab.pdf",garbage=4,deflate=True)
