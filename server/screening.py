from io import BytesIO
from zipfile import ZipFile
import re
from xml.etree import ElementTree
from .catalog import skills

def parse(data,ext):
    if ext=='pdf':
        from pypdf import PdfReader
        pdf=PdfReader(BytesIO(data))
        if len(pdf.pages)>30: raise ValueError()
        text='\n'.join(p.extract_text() for p in pdf.pages)
    elif ext=='docx':
        with ZipFile(BytesIO(data)) as f:
            path='word/document.xml'
            if f.getinfo(path).file_size>12_000_000: raise ValueError()
            xml=f.read(path)
            if b'<!DOCTYPE' in xml: raise ValueError()
            text=' '.join(x.text or '' for x in ElementTree.fromstring(xml).iter() if x.tag.endswith('}t'))
    elif ext in ['txt','md']:
        text=data.decode('utf-8-sig')
    else: raise ValueError()
    if not text.strip(): raise ValueError()
    def find(regex):
        m=re.search(regex,text,re.I)
        return m[1] if m else ''
    phone=re.sub(r'\D','',''.join(find(r'((?:\+?91[-\s]?)?[6-9](?:[-\s]?\d){9})\b')))
    return dict(name=text.strip().splitlines()[0][:70],email=find(r'([\w.+-]+@[\w.-]+\.\w+)'),
        phone='+91'+phone[-10:] if phone else '',skills=skills(text),cgpa=find(r'(?:cgpa|gpa)\s*[:=-]?\s*(\d+(?:\.\d+)?)'),
        stream=find(r'\b(CSE|ECE|IT|AI/ML|Computer Science|Information Technology)\b'),year=find(r'\b(20[2-3]\d)\b'),
        portfolio=find(r'(https?://(?:www\.)?github.com/[\w./-]+)'))

# Each row: topic, prompt, correct option, two distractors. Order is shuffled per attempt.
BANK=[
[
('Node.js','Which queue runs Promise reactions?','Microtask queue','Timer queue','File descriptor table'),
('Async','What does an async function return?','A Promise','An event emitter','A thread'),
('React','What identifies sibling elements across reorders?','Stable keys','CSS classes','DOM depth'),
('SQL','Which join retains unmatched left rows?','LEFT JOIN','INNER JOIN','CROSS JOIN'),
('REST','Which method is defined as idempotent?','PUT','POST','CONNECT')],
[
('RAG','What comes before grounded generation in RAG?','Retrieving context','Deleting the index','Training from scratch'),
('Python','Which type is immutable?','Tuple','List','Set'),
('Vectors','What does cosine similarity measure?','Directional alignment','String length','Token count'),
('Prompts','What is a prompt chain?','Linked model calls','A graphics driver','A loss function'),
('Fine-tuning','What changes during supervised fine-tuning?','Trainable parameters','Only prompt text','Only retrieval results')],
[
('Search','Binary search on a sorted array takes worst-case time of','O(log n)','O(1)','O(n²)'),
('Graphs','Which structure supports breadth-first search?','Queue','Stack','Heap only'),
('Recursion','What stops a recursive function from calling itself?','Base case','Loop invariant','Hash code'),
('DP','What does memoization store?','Subproblem results','Only input length','Only call depth'),
('Trees','Inorder traversal of a binary search tree returns','Sorted keys','Random keys','Levels')],
[
('Pointers','What does *p do for a valid int pointer?','Dereferences p','Frees p','Increments p'),
('POSIX','Which call creates a child process?','fork','read','close'),
('Threads','Which primitive provides mutual exclusion?','Mutex','Socket','Pipe'),
('Memory','Which C++ construct ties resource lifetime to object lifetime?','RAII','RTTI','ADL'),
('Network','Which protocol provides an ordered byte stream?','TCP','UDP','ICMP')],
[
('DOM','What does querySelector return when nothing matches?','null','An empty array','false'),
('CSS','Which layout model uses rows and columns?','Grid','Inline','Float'),
('Events','Which method prevents a cancelable default action?','preventDefault','stopPropagation','focus'),
('Performance','Which API schedules work before repaint?','requestAnimationFrame','alert','localStorage'),
('Security','Which cookie attribute blocks JavaScript reads?','HttpOnly','Path','Expires')]
]
