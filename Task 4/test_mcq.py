
from mcq_generator import generate_mcqs

text = """
Cache memory is a small, high-speed memory
located between the CPU and main memory.
It stores frequently accessed data to reduce
memory access time.
"""

questions = generate_mcqs(text, 3)

for q in questions:
    print(q)
    print("--------------------")
