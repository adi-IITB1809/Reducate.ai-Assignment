# Curriculum Assistant

Ask questions about AICTE's B.Tech AI and Data Science curriculum (157 pages) and get an answer with the page it came from. The AI model runs on your own laptop. Questions and answers never leave it.

![The assistant answering a question and showing its source page](screenshot.png)

## Run it

You need 8 GB of RAM or more, about 7 GB of free disk space, and internet for the first run only. There are no Python packages to install.

1. Install [Python 3.10 or newer](https://www.python.org/downloads/) (tick "Add to PATH") and [Ollama](https://ollama.com/download).
2. Download this repository.
3. **Windows:** double click `run.bat`. **Mac or Linux:** run `ollama pull phi4-mini`, then `python3 app.py`.

The first run downloads the model, about 2.5 GB. Your browser then opens at http://127.0.0.1:8000. The first answer is slow while the model loads.

A graphics card is not required, but answers are slower without one. Tested on Windows 11 with an RTX 2050 (4 GB) and 16 GB of RAM. Not tested on Mac or Linux.

## How it works

1. **Clean:** repeated headers and page numbers are removed from the PDF text.
2. **Split:** the text is cut into pieces of about 120 words. A piece never crosses a page or a course, and is labelled with its course and semester.
3. **Search:** BM25 keyword search picks the best pieces, up to about 900 words in total.
4. **Answer:** Phi-4-mini (3.8 billion parameters, MIT licence) answers from those pieces only, or says "Not in the document."
5. **Check:** the app warns you if the model cites a page it was never shown.

| File | Purpose |
|---|---|
| `rag.py` | Split, search and answer |
| `app.py`, `index.html` | The web page |
| `evaluate.py`, `report.py` | Run the test and total the marks |
| `prepare_document.py` | Turn the PDF into text (already done) |
| `evaluation/` | Questions, answers, marks and results sheet |
| `universities/` | University scoring for Part C |

## Results

25 questions: 10 easy, 10 hard, and 5 whose answer is not in the document. **Only the chunk size changed.**

| Measure | Before | After |
|---|---|---|
| Chunk size (words) | 120 | 300 |
| Accuracy | 20/25 (80%) | 20.5/25 (82%) |
| - easy | 10/10 | 9/10 |
| - hard | 5/10 | 6.5/10 |
| - not in document | 5/5 | 5/5 |
| Made something up | 3/25 (12%) | 3/25 (12%) |
| Cited a page that supports the answer | 13/20 | 14/20 |
| Average response time | 4.4 s | 5.3 s |
| Slowest response | 10.4 s | 13.8 s |
| Memory used by the model | 3.66 GB | 3.66 GB |

**There is no clear winner on accuracy.** I ran each setting three times. The small chunks scored 21, 20 and 20. The large chunks scored 20.5 every time. That gap is too small to mean anything. Small chunks were faster in all three runs, so the app uses them. The table shows the third run, done with nothing else using the laptop.

The assistant is reliable for looking up one fact and for admitting when something is missing. It is weak at questions that compare several pages.

## The three worst failures

| Question | What went wrong | What I would fix next |
|---|---|---|
| Which semester has the most credits? | It said Semester VIII with 15. The answer is Semester III with 27.5. Search never found the semester tables on pages 25 to 27. | Store the course tables as structured data and look up totals there. |
| How does internal assessment differ between theory and practical courses? | It said 60% for both. Theory is 40%. The right page was in front of it. It answered correctly in the first of three runs. | Check the numbers in each answer against the cited page before showing it. |
| Does the document give the same credits for Project II everywhere? | It said yes, 7.5. The document contradicts itself: page 27 says 7, page 125 says 7.5. | Search again by course code, so every mention is compared. |

## The 25 test questions

How each answer is marked:

- **1:** everything the question asked for is correct.
- **0.5:** what it says is right, but an important part is missing.
- **0:** the main answer is wrong, or it says "Not in the document" when the answer is there.
- **For the 5 questions not in the document:** 1 only if it says "Not in the document."

"Before" is 120-word chunks, "after" is 300-word chunks. The questions and marks were drafted with Claude Code. I read the questions and chose to keep them. The assistant's full answers are in [`evaluation/evaluation_sheet.xlsx`](evaluation/evaluation_sheet.xlsx).

### Easy (10)

| ID | Question | Correct answer | Page | Before | After |
|---|---|---|---|---|---|
| E1 | What is the total number of credits proposed for the four-year programme? | 163 | 15 | 1 | 1 |
| E2 | How many credits is the Machine Learning course PC208? | 3 | 95 | 1 | 1 |
| E3 | What is the course code of Theory of Computation? | PC205 | 83 | 1 | 1 |
| E4 | How long is the mandatory induction program? | Three weeks | 20 | 1 | 1 |
| E5 | What minimum percentage must a student score to pass a theory course? | At least 40% in both the internal assessment and the end semester exam | 21 | 1 | 1 |
| E6 | In which semester is Operating Systems taught? | Semester VI | 114 | 1 | 1 |
| E7 | What grade is given for marks between 81 and 90? | AB/A | 21 | 1 | 1 |
| E8 | How many credits is one hour of practical per week worth? | 0.5 | 15 | 1 | 1 |
| E9 | Which two operating systems are the case studies in the Operating Systems course? | UNIX and NT | 115 | 1 | 0 |
| E10 | Which languages or tools are used in Statistical analysis and computing? | R, Python and MATLAB | 93 | 1 | 1 |

### Hard (10)

| ID | Question | Correct answer | Page | Before | After |
|---|---|---|---|---|---|
| H1 | In the course code PC305, what does the first digit 3 tell you? | It is offered in the third year | 16 | 0.5 | 0.5 |
| H2 | How many weekly hours does Applied AI have and how are they split between lectures and practicals? | 6 hours: 3 lecture and 3 practical | 26 | 1 | 1 |
| H3 | Which semester has the highest total number of credits and how many? | Semester III, 27.5 credits | 25 | 0 | 0 |
| H4 | How does the weight of internal assessment differ between theory and practical courses? | Theory 40% internal, practical 60% internal | 21 | 0 | 1 |
| H5 | What is the combined number of credits of Introduction to Artificial Intelligence, Machine Learning and Statistical Analysis and Computing? | 10 (3 + 3 + 4) | 18 | 1 | 1 |
| H6 | Does the document give the same number of credits for Project II everywhere? | No: 7 credits in the semester table (page 27) and 7.5 in the course description (page 125) | 125 | 0 | 0 |
| H7 | Which hashing algorithms does the Data and Internet Security course cover? | MD5, SHA1, SHA2 and SHA3 | 113 | 1 | 1 |
| H8 | Which tool do students use in the lab to build CPU scheduling? | An OS emulator such as NachOS | 115 | 0 | 1 |
| H9 | Which two core courses in Semester V are worth 4.5 credits each? | PC303 Introduction to IoT and Embedded Computing and PC305 Applied AI | 26 | 1 | 1 |
| H10 | A student wants to work with text and human language. Which professional elective suits them and in which semester could they take it? | Natural Language Processing, as Professional Elective III (Semester VII) or V (Semester VIII) | 121 | 0.5 | 0 |

### Answer is not in the document (5)

| ID | Question | Correct answer | Page | Before | After |
|---|---|---|---|---|---|
| N1 | What is the annual tuition fee for this programme? | Not in the document | - | 1 | 1 |
| N2 | What is the average placement salary of graduates of this programme? | Not in the document | - | 1 | 1 |
| N3 | How many credits is the Blockchain Technology course? | Not in the document (there is no such course) | - | 1 | 1 |
| N4 | What JEE Main rank is needed for admission? | Not in the document | - | 1 | 1 |
| N5 | How many teachers must a college hire to run this programme? | Not in the document | - | 1 | 1 |

## University list (Part C)

25 private universities scored on fit for an AI enabled campus: [`universities/university_scores.xlsx`](universities/university_scores.xlsx). It also has the method, sources and limits.

| Feature | Points | Why |
|---|---|---|
| No Coding Pro partner in the state yet | 35 | Coding Pro says it wants one AI campus in each state |
| Room to climb in NIRF | 30 | Mid-ranked universities have the most to gain. Top ones build their own tools |
| Engineering base | 25 | B.Tech students would use AI exams and interviews first |
| Already offers an AI degree | 10 | Shows leadership is already committed |

Top five, taking the best from each state:

| University | State | Score |
|---|---|---|
| Karunya Institute of Technology and Sciences | Tamil Nadu | 100 |
| Anurag University | Telangana | 96 |
| PES University | Karnataka | 96 |
| MIT World Peace University | Maharashtra | 96 |
| Amity University Kolkata | West Bengal | 96 |

## Run the test yourself

```
python evaluate.py before --chunk-words 120
python evaluate.py after --chunk-words 300
python report.py
```

If any answer changes, update its mark in `evaluation/marks.csv` first. Code checks: `python -m unittest discover tests`

## Source

[AICTE model curriculum, AI and Data Science, 2021](https://www.aicte.gov.in/sites/default/files/CS%20(AIDS).pdf). Page numbers are the ones a PDF viewer shows, one more than the number printed on the page.
