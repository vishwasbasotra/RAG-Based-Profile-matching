import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# Candidate profiles definition
CANDIDATES = [
    {
        "name": "Alex Mercer",
        "skills": ["Python", "PyTorch", "TensorFlow", "Machine Learning", "Deep Learning", "SQL"],
        "exp_years": 6,
        "education": "Master of Science in Computer Science, Stanford University",
        "role": "Machine Learning Engineer",
        "history": [
            ("Lead ML Engineer at NeuralTech", "Jan 2022 - Present", "Developed and deployed deep learning models for NLP and computer vision. Managed PyTorch model pipelines and SQL databases."),
            ("ML Researcher at AI Labs", "Jun 2020 - Dec 2021", "Trained TensorFlow models for predictive analytics. Maintained code base in Python and optimized data processing.")
        ]
    },
    {
        "name": "Sarah Connor",
        "skills": ["Python", "FastAPI", "Docker", "Kubernetes", "AWS", "SQL", "Git"],
        "exp_years": 8,
        "education": "Bachelor of Technology in Information Technology, MIT",
        "role": "Senior Backend Developer",
        "history": [
            ("Senior Backend Architect at CloudWorks", "Mar 2021 - Present", "Designed scalable REST APIs using FastAPI and Python. Containerized microservices using Docker and deployed on Kubernetes on AWS."),
            ("Software Engineer at WebSolutions", "Jul 2018 - Feb 2021", "Built backend systems using Django and SQL databases. Conducted CI/CD deployments and Git version control.")
        ]
    },
    {
        "name": "John Connor",
        "skills": ["React", "JavaScript", "TypeScript", "HTML", "CSS", "Git", "Node.js"],
        "exp_years": 3,
        "education": "Bachelor of Science in Software Engineering, UC Berkeley",
        "role": "Frontend Developer",
        "history": [
            ("Frontend Developer at UI Innovations", "Sep 2023 - Present", "Developed web applications using React, TypeScript, and modern CSS. Collaborated with designers for optimal UI/UX."),
            ("Junior Web Dev at DevShop", "Jan 2022 - Aug 2023", "Maintained web pages using JavaScript, HTML, and CSS. Managed branch deployments via Git.")
        ]
    },
    {
        "name": "Ellen Ripley",
        "skills": ["AWS", "Terraform", "Ansible", "Docker", "Kubernetes", "Jenkins", "Linux", "Python"],
        "exp_years": 10,
        "education": "Bachelor of Science in Systems Engineering, University of Washington",
        "role": "DevOps Architect",
        "history": [
            ("Principal DevOps Engineer at OrbitSys", "Feb 2020 - Present", "Automated infrastructure deployments using Terraform and Ansible. Managed Kubernetes clusters and Jenkins CI/CD on AWS."),
            ("Systems Administrator at Weyland Corp", "Aug 2016 - Jan 2020", "Maintained Linux systems and network security. Built Docker containers and scripts in Python.")
        ]
    },
    {
        "name": "Bruce Banner",
        "skills": ["Python", "Pandas", "Numpy", "Scikit-Learn", "Tableau", "SQL", "Spark"],
        "exp_years": 12,
        "education": "Ph.D. in Nuclear Physics & Data Analysis, Caltech",
        "role": "Lead Data Scientist",
        "history": [
            ("Director of Data Science at Gamma Corp", "May 2018 - Present", "Led data analytics and statistical modeling. Built ETL pipelines in Spark and pandas. Designed Tableau reporting charts."),
            ("Senior Data Analyst at Shield Labs", "Sep 2014 - Apr 2018", "Conducted SQL query optimizations and predictive analysis using Scikit-Learn. Extracted insights from experimental datasets.")
        ]
    },
    {
        "name": "Peter Parker",
        "skills": ["Java", "Spring Boot", "MySQL", "Rest Api", "Git", "Docker", "Kubernetes"],
        "exp_years": 4,
        "education": "Bachelor of Science in Computer Science, Empire State University",
        "role": "Java Developer",
        "history": [
            ("Software Engineer at DailyBugle Tech", "Jun 2022 - Present", "Developed backend services using Java and Spring Boot. Maintained REST APIs and MySQL databases."),
            ("Associate Engineer at WebCorp", "Jun 2021 - May 2022", "Assisted in backend Java engineering. Managed database migrations and code commits via Git.")
        ]
    },
    {
        "name": "Tony Stark",
        "skills": ["Python", "C++", "Docker", "Kubernetes", "ROS", "Git", "Linux", "Machine Learning"],
        "exp_years": 15,
        "education": "Ph.D. in Mechanical Engineering & Robotics, MIT",
        "role": "Robotics & AI Lead",
        "history": [
            ("Chief AI Architect at Stark Industries", "Jan 2015 - Present", "Pioneered autonomous system designs using C++ and Python. Integrated ROS nodes, machine learning models, and Docker environments on Linux."),
            ("Robotics Engineer at Stark Labs", "Jun 2011 - Dec 2014", "Developed real-time embedded systems and device drivers. Executed hardware integrations.")
        ]
    },
    {
        "name": "Diana Prince",
        "skills": ["Project Management", "Agile", "Scrum", "Jira", "Tableau", "SQL"],
        "exp_years": 9,
        "education": "Master of Business Administration, Georgetown University",
        "role": "Technical Product Manager",
        "history": [
            ("Senior Product Manager at Justice Analytics", "Oct 2021 - Present", "Led product vision, roadmap, and sprint planning in Jira. Managed cross-functional Agile teams. Tracked analytics in Tableau."),
            ("Product Owner at Athena Tech", "Sep 2017 - Sep 2021", "Gathered requirements and managed product backlog using Scrum methodologies. Conducted SQL queries for usage audits.")
        ]
    },
    {
        "name": "Clark Kent",
        "skills": ["Python", "Nlp", "Rest Api", "Fastapi", "SQL", "Git"],
        "exp_years": 5,
        "education": "Bachelor of Science in Journalism & Technical Writing, Metropolis University",
        "role": "Technical Writer & Python Developer",
        "history": [
            ("Developer Advocate at Planet Tech", "May 2022 - Present", "Wrote developer guides and built sample code in Python and FastAPI. Analyzed API usage statistics via SQL."),
            ("Technical Content Analyst at DailyPlanet Web", "Jun 2021 - Apr 2022", "Conducted semantic keyword profiling and documentation indexing. Automated parser scripts.")
        ]
    },
    {
        "name": "Arthur Curry",
        "skills": ["Python", "SQL", "Postgresql", "Airflow", "Spark", "Data Engineering"],
        "exp_years": 7,
        "education": "Bachelor of Science in Oceanography & IT, University of Maine",
        "role": "Data Engineer",
        "history": [
            ("Senior Data Engineer at Atlantis Systems", "Jan 2023 - Present", "Designed pipelines in Apache Spark and Airflow. Managed relational structures in PostgreSQL."),
            ("Data Engineer at Marine Analytics", "Jun 2019 - Dec 2022", "Built ETL workflows and optimized SQL database schemas. Managed data streams.")
        ]
    }
]

# Generate more candidates automatically to reach 30+ (35 total)
# We will duplicate the templates with changed names and details to represent varying experience levels
first_names = ["James", "Patricia", "Robert", "Jennifer", "Michael", "Elizabeth", "William", "Linda", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa", "Matthew", "Betty", "Anthony"]
last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White", "Harris"]

for i in range(25):
    fname = first_names[i % len(first_names)]
    lname = last_names[i % len(last_names)]
    # Use one of the candidate templates based on modulo
    template = CANDIDATES[i % len(CANDIDATES)]
    name = f"{fname} {lname}"
    
    # Modify experience years and years in history
    base_exp = (i % 8) + 1  # 1 to 8 years experience
    skills_slice = template["skills"][:(i % len(template["skills"])) + 3]
    if "Python" not in skills_slice and i % 2 == 0:
        skills_slice.append("Python")
        
    history = []
    for idx, (job, span, desc) in enumerate(template["history"]):
        start_year = 2026 - base_exp
        end_year = 2026 if idx == 0 else start_year + (base_exp // 2)
        history.append((f"{job} (Contract)", f"Jun {start_year} - Dec {end_year}", desc))
        
    CANDIDATES.append({
        "name": name,
        "skills": list(set(skills_slice)),
        "exp_years": base_exp,
        "education": template["education"],
        "role": template["role"],
        "history": history
    })

# Job Descriptions Definition
JDS = [
    {
        "id": "jd_ml_engineer",
        "text": """
        Position: Machine Learning Engineer
        Location: Remote
        Experience Required: 5+ years
        
        We are seeking a Machine Learning Engineer with at least 5 years of experience to design and deploy deep learning models. 
        The ideal candidate will have extensive hands-on experience with Python and PyTorch. 
        Must have strong skills in SQL for data extraction and preprocessing.
        
        Must-Have Requirements:
        - 5+ years of software experience
        - Python
        - PyTorch
        - SQL
        """
    },
    {
        "id": "jd_devops_architect",
        "text": """
        Position: Senior DevOps Engineer
        Location: Hybrid
        Experience Required: 8+ years
        
        We are looking for a DevOps Architect to lead our cloud infrastructure automation. 
        Required: 8+ years of experience in systems engineering and automation.
        
        Key skills:
        - Terraform (infrastructure as code)
        - Docker and Kubernetes cluster management
        - AWS Cloud services
        - Ansible
        """
    },
    {
        "id": "jd_frontend_react",
        "text": """
        Position: Frontend Developer (React)
        Location: On-site
        Experience Required: 3+ years
        
        We are hiring a React developer to join our product team. 
        Must have at least 3 years of web development experience.
        
        Required Stack:
        - React
        - TypeScript
        - JavaScript
        - Git
        """
    },
    {
        "id": "jd_data_engineer",
        "text": """
        Position: Data Engineer
        Location: Remote
        Experience Required: 5+ years
        
        We are building a modern data platform and need a Data Engineer. 
        Must have 5+ years of experience working with ETL pipelines.
        
        Skills:
        - Python
        - PostgreSQL
        - Apache Spark or Airflow
        - SQL
        """
    },
    {
        "id": "jd_python_backend",
        "text": """
        Position: Senior Python Developer
        Location: Remote
        Experience Required: 6+ years
        
        Seeking a Senior Python developer to construct high-performance REST APIs. 
        Must-have 6+ years of Python software engineering.
        
        Tech Stack:
        - Python
        - FastAPI or Django
        - Docker
        - AWS
        """
    },
    {
        "id": "jd_java_developer",
        "text": """
        Position: Java Developer
        Location: Hybrid
        Experience Required: 4+ years
        
        Seeking a Java engineer to develop microservices. 
        Must have 4+ years of Java backend experience.
        
        Technologies:
        - Java
        - Spring Boot
        - MySQL
        - REST API
        """
    }
]


def create_txt_resume(filepath: str, cand: dict):
    lines = []
    lines.append(cand["name"])
    lines.append(f"Email: {cand['name'].lower().replace(' ', '.')}@example.com | Phone: 555-0199")
    lines.append("")
    lines.append("PROFESSIONAL SUMMARY")
    lines.append(f"Experienced {cand['role']} specializing in building systems and integrating solutions.")
    lines.append("")
    lines.append("TECHNICAL SKILLS")
    lines.append(", ".join(cand["skills"]))
    lines.append("")
    lines.append("WORK EXPERIENCE")
    for job, span, desc in cand["history"]:
        lines.append(f"{job} | {span}")
        lines.append(desc)
        lines.append("")
    lines.append("EDUCATION")
    lines.append(cand["education"])
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def create_pdf_resume(filepath: str, cand: dict):
    # Set up ReportLab canvas
    c = canvas.Canvas(filepath, pagesize=letter)
    width, height = letter
    
    c.setFont("Helvetica-Bold", 20)
    c.drawString(50, height - 50, cand["name"])
    
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 70, f"Email: {cand['name'].lower().replace(' ', '.')}@example.com | Phone: 555-0199")
    c.line(50, height - 80, width - 50, height - 80)
    
    y = height - 105
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "PROFESSIONAL SUMMARY")
    y -= 15
    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Experienced {cand['role']} specializing in building systems and integrating solutions.")
    
    y -= 30
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "TECHNICAL SKILLS")
    y -= 15
    c.setFont("Helvetica", 10)
    c.drawString(50, y, ", ".join(cand["skills"]))
    
    y -= 30
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "WORK EXPERIENCE")
    for job, span, desc in cand["history"]:
        y -= 20
        c.setFont("Helvetica-Bold", 10)
        c.drawString(50, y, f"{job}  ({span})")
        y -= 15
        c.setFont("Helvetica", 10)
        
        # Simple line wrapping for short text
        if len(desc) > 85:
            c.drawString(50, y, desc[:85])
            y -= 12
            c.drawString(50, y, desc[85:])
        else:
            c.drawString(50, y, desc)
            
    y -= 40
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "EDUCATION")
    y -= 15
    c.setFont("Helvetica", 10)
    c.drawString(50, y, cand["education"])
    
    c.save()


def main():
    resumes_dir = "./data/resumes"
    jds_dir = "./data/job_descriptions"
    os.makedirs(resumes_dir, exist_ok=True)
    os.makedirs(jds_dir, exist_ok=True)

    print(f"Generating {len(CANDIDATES)} candidates in {resumes_dir}...")
    for idx, cand in enumerate(CANDIDATES):
        filename_base = cand["name"].lower().replace(" ", "_")
        # Split half TXT and half PDF
        if idx % 2 == 0:
            filepath = os.path.join(resumes_dir, f"{filename_base}.pdf")
            create_pdf_resume(filepath, cand)
        else:
            filepath = os.path.join(resumes_dir, f"{filename_base}.txt")
            create_txt_resume(filepath, cand)

    print(f"Generating {len(JDS)} JDs in {jds_dir}...")
    for jd in JDS:
        filepath = os.path.join(jds_dir, f"{jd['id']}.txt")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(jd["text"].strip())

    print("Data generation finished successfully.")


if __name__ == "__main__":
    main()
