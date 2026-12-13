"""Join the revised laboratory pages and the standalone continuation. Run after pdflatex english.tex."""
import fitz
lab=fitz.open("report/lab.pdf")
en=fitz.open("report/english.pdf")
assert len(lab)==5 and len(en)==9
lab.insert_pdf(en)
lab.set_toc([[1,"1  Laboratory practical",1],
 [1,"2  Robot air hockey and manipulator control",6],
 [2,"Challenge results and controller design",6],
 [2,"Hitting configuration, accuracy and speed",7],
 [1,"3  A controlled change of the ready posture",8],
 [1,"4  Initial posture, joint limits and return performance",9],
 [2,"4.1  How joint 2 slows a sideways correction",9],
 [2,"4.2  Contact and successful returns",10],
 [2,"4.3  Controlled intervention",11],
 [2,"4.4  Contact geometry",11],
 [2,"4.5  Change of limiting joint",12],
 [1,"5  Discussion",13],
 [1,"6  Conclusion",13],
 [1,"References, reproducibility and scope",14]])
lab.set_metadata({"title":"Initial Posture and Joint Limits in Robot Air Hockey","author":"Ryosei FURUMAI","subject":"MANIP | Robot air hockey, joint limits and return performance"})
urls={3:"https://modernrobotics.northwestern.edu/",4:"https://arxiv.org/abs/2107.06140",5:"https://roboticsproceedings.org/rss21/p115.html",6:"https://github.com/AirHockeyChallenge/air_hockey_challenge",7:"https://arxiv.org/abs/2406.00518",8:"https://doi.org/10.1177/027836498500400201",9:"https://proceedings.neurips.cc/paper_files/paper/2024/file/12ba5de27afcff1a5c796de4a6392154-Paper-Datasets_and_Benchmarks_Track.pdf"}
page=lab[13]
for n,url in urls.items():
    alert=page.search_for('[%d]'%n)[0]
    page.insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(alert.x0,alert.y0,529,alert.y1),'uri':url})
lab.save('MANIP_Furumai.pdf',garbage=4,deflate=True)
