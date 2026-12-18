from django.db import transaction
from django.utils import timezone
from courses.models import (
    Course,
    CourseCatalog,
    Enrollment,
    Lesson,
    LessonProgress,
    Module,
)
from quizzes.models import QuizAttempt

# Preserved external catalog defaults
DEFAULT_CATALOG_COURSES = [
    {
        'title': 'CS50: Introduction to Computer Science',
        'platform': 'edX',
        'instructor': 'David J. Malan (Harvard)',
        'category': 'Computer Science',
        'level': 'Beginner',
        'course_url': 'https://www.edx.org/learn/computer-science/harvard-university-cs50-s-introduction-to-computer-science',
        'description': 'Foundational computer science covering algorithms, data structures, C, Python, SQL, and web development.',
    },
    {
        'title': 'Machine Learning Specialization',
        'platform': 'Coursera',
        'instructor': 'Andrew Ng (Stanford / DeepLearning.AI)',
        'category': 'AI & Machine Learning',
        'level': 'Intermediate',
        'course_url': 'https://www.coursera.org/specializations/machine-learning-introduction',
        'description': 'Supervised learning, neural networks, decision trees, and unsupervised ML fundamentals.',
    },
    {
        'title': 'Database Management System (DBMS)',
        'platform': 'NPTEL',
        'instructor': 'Prof. Partha Pratim Das (IIT Kharagpur)',
        'category': 'Databases',
        'level': 'Intermediate',
        'course_url': 'https://nptel.ac.in/courses/106105175',
        'description': 'Relational algebra, SQL, normalization, indexing, concurrency control, and transactions.',
    },
]


def ensure_default_catalog_seeded():
    if CourseCatalog.objects.exists():
        return
    CourseCatalog.objects.bulk_create([CourseCatalog(**item) for item in DEFAULT_CATALOG_COURSES])


DEFAULT_LMS_COURSES = [
    {
        'title': 'Python Programming Fundamentals',
        'slug': 'python-programming-fundamentals',
        'category': 'Programming',
        'difficulty': 'beginner',
        'estimated_duration': '4h 30m',
        'thumbnail_url': 'https://images.unsplash.com/photo-1526379095098-d400fd0bf935?auto=format&fit=crop&w=900&q=80',
        'description': 'Master Python syntax, control flow, functions, collections, and object-oriented design with practical exercises.',
        'learning_objectives': [
            'Write clean, idiomatic Python scripts using variables, loops, and functions.',
            'Manipulate lists, dictionaries, sets, and tuples for real-world data tasks.',
            'Design reusable classes using object-oriented programming principles.',
        ],
        'prerequisites': ['Basic computer literacy', 'No prior coding experience required'],
        'modules': [
            {
                'title': 'Getting Started with Python',
                'description': 'Variables, data types, operators, and core expressions.',
                'lessons': [
                    {
                        'title': 'Variables, Types, and Expressions',
                        'description': 'Understand dynamic typing, numbers, strings, and type conversion in Python.',
                        'duration': 15,
                        'video_url': 'https://www.youtube.com/embed/rfscVS0vtbw',
                        'content': (
                            'Python is a dynamically typed, interpreted programming language designed for readability.\n\n'
                            '### Core Data Types\n'
                            '- **int & float:** Numeric types for integers and floating-point decimals.\n'
                            '- **str:** Immutable Unicode character sequences enclosed in single or double quotes.\n'
                            '- **bool:** Logical truth values `True` and `False` used in conditions.\n\n'
                            '### Variable Binding\n'
                            'In Python, variables are labels bound to objects using `=`. You can inspect an object\'s type with `type(value)` and convert explicitly with `int()`, `float()`, or `str()`. Clear naming using snake_case keeps programs maintainable.'
                        ),
                        'downloadable_resources': [
                            {'title': 'Python Cheatsheet (Official Docs)', 'url': 'https://docs.python.org/3/tutorial/introduction.html'}
                        ],
                    },
                    {
                        'title': 'Control Flow: Conditionals and Loops',
                        'description': 'Make decisions with if/elif/else and automate repetition using for and while loops.',
                        'duration': 20,
                        'content': (
                            'Control flow determines the order in which statements execute.\n\n'
                            '### Conditional Branching\n'
                            'Use `if`, `elif`, and `else` blocks separated by consistent 4-space indentation. Combine conditions cleanly using logical operators `and`, `or`, and `not`.\n\n'
                            '### Iteration with Loops\n'
                            '- **`for` loops:** Iterate directly over sequences such as lists, strings, or `range(start, stop)`.\n'
                            '- **`while` loops:** Repeat until a condition becomes false, avoiding infinite loops by updating loop state.\n'
                            '- Use `break` to exit early and `continue` to skip to the next iteration.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
            {
                'title': 'Data Structures & Functions',
                'description': 'Organize logic with reusable functions and built-in collections.',
                'lessons': [
                    {
                        'title': 'Functions, Parameters, and Scope',
                        'description': 'Write modular functions with default arguments, return values, and local scope.',
                        'duration': 20,
                        'content': (
                            'Functions break complex problems into small, testable units.\n\n'
                            '### Defining Functions\n'
                            'Use `def function_name(param1, param2=default):` and return results with `return`.\n\n'
                            '### Variable Scope (LEGB Rule)\n'
                            'Python resolves names in Local, Enclosing, Global, and Built-in order. Prefer passing arguments explicitly and returning values rather than mutating global variables.'
                        ),
                        'downloadable_resources': [],
                    },
                    {
                        'title': 'Lists, Dictionaries, and Sets',
                        'description': 'Choose the right built-in collection for fast lookup and ordered storage.',
                        'duration': 25,
                        'content': (
                            'Choosing the right data structure improves both clarity and performance.\n\n'
                            '- **List (`[]`):** Ordered, mutable sequence supporting indexing, slicing, and comprehensions.\n'
                            '- **Tuple (`()`):** Ordered, immutable sequence ideal for fixed records.\n'
                            '- **Dictionary (`{k: v}`):** Key-value hash map offering O(1) average lookup.\n'
                            '- **Set (`set()`):** Unordered collection of unique elements supporting union and intersection.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
            {
                'title': 'Object-Oriented Python',
                'description': 'Model real-world entities with classes, methods, and inheritance.',
                'lessons': [
                    {
                        'title': 'Classes, Objects, and Encapsulation',
                        'description': 'Create blueprints with __init__, instance attributes, and methods.',
                        'duration': 25,
                        'content': (
                            'Object-Oriented Programming (OOP) bundles data and behavior together.\n\n'
                            '### Anatomy of a Class\n'
                            'The `__init__(self, ...)` initializer sets up instance state when an object is instantiated. Instance methods take `self` as their first parameter to access attributes.\n\n'
                            '### Inheritance\n'
                            'Subclasses inherit attributes and methods from a parent class, overriding methods where specialized behavior is needed while keeping shared logic DRY.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
        ],
    },
    {
        'title': 'Artificial Intelligence & Machine Learning Foundations',
        'slug': 'ai-and-machine-learning-foundations',
        'category': 'Artificial Intelligence',
        'difficulty': 'intermediate',
        'estimated_duration': '6h 00m',
        'thumbnail_url': 'https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=900&q=80',
        'description': 'Understand supervised learning, model evaluation, gradient descent, and modern neural network architectures.',
        'learning_objectives': [
            'Distinguish supervised, unsupervised, and reinforcement learning paradigms.',
            'Train and evaluate regression and classification models without overfitting.',
            'Explain how neural networks learn representations via backpropagation.',
        ],
        'prerequisites': ['Basic Python programming', 'High-school algebra and probability'],
        'modules': [
            {
                'title': 'Core Machine Learning Concepts',
                'description': 'Problem framing, features, labels, and generalization.',
                'lessons': [
                    {
                        'title': 'Supervised vs. Unsupervised Learning',
                        'description': 'Learn how labeled and unlabeled datasets drive different ML tasks.',
                        'duration': 18,
                        'content': (
                            'Machine learning algorithms learn patterns from data rather than relying solely on hard-coded rules.\n\n'
                            '### Learning Paradigms\n'
                            '- **Supervised Learning:** Learns a mapping from input features X to known target labels y (e.g., Regression for continuous values, Classification for discrete categories).\n'
                            '- **Unsupervised Learning:** Discovers hidden structure in unlabeled data (e.g., K-Means clustering, PCA dimensionality reduction).\n'
                            '- **Reinforcement Learning:** An agent learns actions in an environment by maximizing cumulative rewards.'
                        ),
                        'downloadable_resources': [],
                    },
                    {
                        'title': 'Bias-Variance Tradeoff & Model Evaluation',
                        'description': 'Prevent underfitting and overfitting using train/validation/test splits.',
                        'duration': 22,
                        'content': (
                            'A model is only useful if it generalizes to unseen data.\n\n'
                            '### Overfitting vs. Underfitting\n'
                            '- **High Bias (Underfitting):** Model is too simple to capture the underlying trend.\n'
                            '- **High Variance (Overfitting):** Model memorizes training noise and fails on test data.\n\n'
                            '### Evaluation Metrics\n'
                            'Split data into Training, Validation, and Test sets. For imbalanced classification, inspect **Precision**, **Recall**, and **F1-score** alongside overall accuracy.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
            {
                'title': 'Optimization & Neural Networks',
                'description': 'Loss functions, gradient descent, and deep learning basics.',
                'lessons': [
                    {
                        'title': 'Gradient Descent & Loss Functions',
                        'description': 'Minimize prediction error iteratively using learning rates and gradients.',
                        'duration': 20,
                        'content': (
                            'Training a parametric model means finding weights that minimize a loss function.\n\n'
                            '### How Gradient Descent Works\n'
                            '1. Compute predictions and measure error (e.g., Mean Squared Error for regression, Cross-Entropy for classification).\n'
                            '2. Calculate the gradient of the loss with respect to each parameter.\n'
                            '3. Update weights in the opposite direction of the gradient scaled by the **learning rate**.\n\n'
                            'Too large a learning rate overshoots the minimum; too small slows convergence.'
                        ),
                        'downloadable_resources': [],
                    },
                    {
                        'title': 'Perceptrons, Activations, and Backpropagation',
                        'description': 'Build intuition for multi-layer neural networks and non-linear activations.',
                        'duration': 25,
                        'content': (
                            'Neural networks stack layers of weighted linear combinations followed by non-linear activation functions.\n\n'
                            '### Common Activation Functions\n'
                            '- **ReLU (`max(0, x)`):** Prevents vanishing gradients in hidden layers.\n'
                            '- **Sigmoid / Softmax:** Maps outputs to probabilities for binary or multi-class classification.\n\n'
                            '### Backpropagation\n'
                            'Backpropagation applies the chain rule of calculus layer by layer from output back to input so every weight receives its exact gradient update.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
        ],
    },
    {
        'title': 'Modern Full-Stack Web Development (React & Django)',
        'slug': 'modern-fullstack-web-development-react-django',
        'category': 'Web Development',
        'difficulty': 'intermediate',
        'estimated_duration': '5h 30m',
        'thumbnail_url': 'https://images.unsplash.com/photo-1547658719-da2b51169166?auto=format&fit=crop&w=900&q=80',
        'description': 'Build secure, scalable web applications connecting a component-driven React UI to a Django REST Framework API.',
        'learning_objectives': [
            'Design RESTful API endpoints with Django REST Framework serializers and permissions.',
            'Manage client state, routing, and authenticated API calls in React.',
            'Implement JWT authentication, CORS protection, and input validation.',
        ],
        'prerequisites': ['HTML, CSS, and JavaScript basics', 'Introductory Python'],
        'modules': [
            {
                'title': 'REST API Design with Django',
                'description': 'Models, serializers, viewsets, and object-level permissions.',
                'lessons': [
                    {
                        'title': 'Serializers, Validation, and HTTP Semantics',
                        'description': 'Transform ORM models into validated JSON APIs using DRF.',
                        'duration': 20,
                        'content': (
                            'Django REST Framework (DRF) bridges relational database models and JSON REST APIs.\n\n'
                            '### Serializers & Validation\n'
                            '`ModelSerializer` maps fields cleanly while enforcing validation rules before data ever hits the database. Always separate read-only fields from writable payload fields to prevent privilege escalation.\n\n'
                            '### HTTP Methods & Status Codes\n'
                            '- `GET` (200 OK) retrieves resources safely.\n'
                            '- `POST` (201 Created) creates new records.\n'
                            '- `PATCH` (200 OK) updates partial fields.\n'
                            '- `401` / `403` enforce authentication and ownership boundaries.'
                        ),
                        'downloadable_resources': [],
                    },
                    {
                        'title': 'JWT Authentication and Ownership Security',
                        'description': 'Protect private endpoints with stateless access tokens and queryset filtering.',
                        'duration': 20,
                        'content': (
                            'Authentication verifies who a user is; authorization verifies what they may access.\n\n'
                            '### Best Practices\n'
                            '- Filter querysets by `request.user` on list endpoints.\n'
                            '- Enforce object-level permission classes (`has_object_permission`) on detail endpoints.\n'
                            '- Keep access token lifetimes short and rotate refresh tokens.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
            {
                'title': 'Interactive React Interfaces',
                'description': 'Hooks, routing, and resilient async UI states.',
                'lessons': [
                    {
                        'title': 'Component Architecture, Hooks, and Routing',
                        'description': 'Structure reusable React components with useState, useEffect, and React Router.',
                        'duration': 22,
                        'content': (
                            'Modern React applications compose small, focused components.\n\n'
                            '### Designing Resilient UI\n'
                            'Every data-driven page should explicitly handle four states:\n'
                            '1. **Loading:** Skeletons or spinners prevent layout jumps.\n'
                            '2. **Empty:** Guide new users to their first action.\n'
                            '3. **Error:** Show friendly messages and retry buttons.\n'
                            '4. **Success:** Clean, responsive data presentation.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
        ],
    },
    {
        'title': 'Database Management Systems & SQL Mastery',
        'slug': 'database-management-systems-sql-mastery',
        'category': 'Database Management',
        'difficulty': 'beginner',
        'estimated_duration': '4h 00m',
        'thumbnail_url': 'https://images.unsplash.com/photo-1544383835-bda2bc66a55d?auto=format&fit=crop&w=900&q=80',
        'description': 'Learn relational modeling, normalization (1NF–BCNF), complex SQL joins, indexing, and ACID transactions.',
        'learning_objectives': [
            'Design normalized relational schemas avoiding update anomalies.',
            'Write complex SQL queries using JOINs, GROUP BY, and subqueries.',
            'Explain B-Tree indexes and ACID transaction guarantees.',
        ],
        'prerequisites': ['None'],
        'modules': [
            {
                'title': 'Relational Modeling & Normalization',
                'description': 'Keys, constraints, and normal forms.',
                'lessons': [
                    {
                        'title': 'Primary Keys, Foreign Keys, and Normal Forms',
                        'description': 'Eliminate redundancy using 1NF, 2NF, 3NF, and BCNF.',
                        'duration': 20,
                        'content': (
                            'Relational databases store structured data across linked tables.\n\n'
                            '### Normalization Levels\n'
                            '- **1NF:** Atomic column values, no repeating groups.\n'
                            '- **2NF:** Every non-key attribute depends on the whole primary key.\n'
                            '- **3NF:** No transitive dependencies between non-key attributes.\n\n'
                            'Foreign keys enforce referential integrity so child rows cannot reference deleted parent records.'
                        ),
                        'downloadable_resources': [],
                    },
                    {
                        'title': 'SQL Joins and Aggregations',
                        'description': 'Combine tables using INNER, LEFT, and GROUP BY queries.',
                        'duration': 22,
                        'content': (
                            'SQL lets you declaratively query and aggregate normalized tables.\n\n'
                            '### Essential Join Types\n'
                            '- **INNER JOIN:** Returns only rows with matching keys in both tables.\n'
                            '- **LEFT JOIN:** Keeps all rows from the left table, filling unmatched right columns with NULL.\n'
                            '- **GROUP BY & HAVING:** Aggregate counts, sums, or averages per group and filter aggregated results.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
            {
                'title': 'Performance & Transactions',
                'description': 'Indexes and ACID reliability.',
                'lessons': [
                    {
                        'title': 'Indexing Strategies & ACID Transactions',
                        'description': 'Speed up reads with indexes and protect writes with atomicity.',
                        'duration': 20,
                        'content': (
                            '### Database Indexes\n'
                            'B-Tree indexes accelerate `WHERE`, `JOIN`, and `ORDER BY` lookups from O(N) table scans to O(log N), at the cost of extra storage and slightly slower writes.\n\n'
                            '### ACID Properties\n'
                            '- **Atomicity:** All operations in a transaction succeed or roll back together.\n'
                            '- **Consistency:** Constraints remain valid.\n'
                            '- **Isolation:** Concurrent transactions do not corrupt each other.\n'
                            '- **Durability:** Committed changes survive crashes.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
        ],
    },
    {
        'title': 'Applied Data Science & Exploratory Analysis',
        'slug': 'applied-data-science-exploratory-analysis',
        'category': 'Data Science',
        'difficulty': 'intermediate',
        'estimated_duration': '4h 45m',
        'thumbnail_url': 'https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=900&q=80',
        'description': 'Turn raw messy datasets into clear insights using data cleaning, descriptive statistics, and visual storytelling.',
        'learning_objectives': [
            'Clean missing values, duplicates, and outliers responsibly.',
            'Summarize distributions using mean, median, variance, and percentiles.',
            'Select appropriate charts to communicate trends accurately.',
        ],
        'prerequisites': ['Basic Python', 'Basic descriptive statistics'],
        'modules': [
            {
                'title': 'Data Wrangling & Statistics',
                'description': 'Preparing real-world datasets for analysis.',
                'lessons': [
                    {
                        'title': 'Handling Missing Data & Outliers',
                        'description': 'Compare dropping, mean/median imputation, and domain-driven cleaning.',
                        'duration': 18,
                        'content': (
                            'Real-world datasets frequently contain missing entries, inconsistent formatting, and extreme values.\n\n'
                            '### Cleaning Strategies\n'
                            '- Inspect missingness patterns before deciding whether to drop or impute.\n'
                            '- Use **median** imputation over mean when distributions are skewed by outliers.\n'
                            '- Document every transformation so analyses stay reproducible.'
                        ),
                        'downloadable_resources': [],
                    },
                    {
                        'title': 'Distributions, Correlation, and Visualization',
                        'description': 'Interpret histograms, boxplots, and correlation coefficients without false causation.',
                        'duration': 20,
                        'content': (
                            'Exploratory Data Analysis (EDA) reveals structure before modeling.\n\n'
                            '### Key Takeaways\n'
                            '- **Correlation vs. Causation:** A strong Pearson correlation `r` shows linear association, not proof of cause.\n'
                            '- **Chart Selection:** Use bar charts for categorical comparisons, line charts for time series, and scatter plots for two continuous variables.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
        ],
    },
    {
        'title': 'Advanced Algorithms & System Architecture',
        'slug': 'advanced-algorithms-system-architecture',
        'category': 'Programming',
        'difficulty': 'advanced',
        'estimated_duration': '6h 30m',
        'thumbnail_url': 'https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=900&q=80',
        'description': 'Deep dive into graph algorithms, dynamic programming, caching, load balancing, and high-throughput backend design.',
        'learning_objectives': [
            'Analyze time/space complexity and optimize recursive problems with memoization.',
            'Implement BFS, DFS, and Dijkstra shortest-path algorithms.',
            'Design scalable systems using caching, queues, and horizontal partitioning.',
        ],
        'prerequisites': ['Data structures proficiency', 'Python or Java/C++ experience'],
        'modules': [
            {
                'title': 'Graph & Dynamic Programming Patterns',
                'description': 'Optimal substructure, memoization, and shortest paths.',
                'lessons': [
                    {
                        'title': 'Dynamic Programming: Memoization vs. Tabulation',
                        'description': 'Break overlapping subproblems into polynomial-time solutions.',
                        'duration': 25,
                        'content': (
                            'Dynamic Programming (DP) solves problems exhibiting **optimal substructure** and **overlapping subproblems**.\n\n'
                            '### Two Approaches\n'
                            '- **Top-Down (Memoization):** Recursive formulation caching results in a hash map or array.\n'
                            '- **Bottom-Up (Tabulation):** Iterative table filling in dependency order, often reducing space complexity.'
                        ),
                        'downloadable_resources': [],
                    },
                    {
                        'title': 'Caching, Rate Limiting, and Scalability',
                        'description': 'Protect backend databases using Redis-style caches and token buckets.',
                        'duration': 25,
                        'content': (
                            'High-scale backend architectures decouple heavy work from request latency.\n\n'
                            '### Core Building Blocks\n'
                            '- **Cache-Aside Pattern:** Check fast in-memory cache first; on miss, query DB and populate cache with a TTL.\n'
                            '- **Rate Limiting:** Protect APIs against abuse with sliding window or token-bucket throttling.\n'
                            '- **Async Workers:** Offload slow tasks (emails, large PDFs) to background job queues.'
                        ),
                        'downloadable_resources': [],
                    },
                ],
            },
        ],
    },
]


def ensure_default_courses_seeded():
    """Populate initial published LMS courses with modules & lessons once if Course table is empty."""
    if Course.objects.exists():
        return

    with transaction.atomic():
        for course_data in DEFAULT_LMS_COURSES:
            modules_data = course_data.get('modules', [])
            course = Course.objects.create(
                title=course_data['title'],
                slug=course_data['slug'],
                category=course_data['category'],
                difficulty=course_data['difficulty'],
                estimated_duration=course_data['estimated_duration'],
                thumbnail_url=course_data['thumbnail_url'],
                description=course_data['description'],
                learning_objectives=course_data['learning_objectives'],
                prerequisites=course_data['prerequisites'],
                is_published=True,
            )
            for m_idx, m_data in enumerate(modules_data, start=1):
                module = Module.objects.create(
                    course=course,
                    title=m_data['title'],
                    description=m_data.get('description', ''),
                    order=m_idx,
                )
                for l_idx, l_data in enumerate(m_data.get('lessons', []), start=1):
                    Lesson.objects.create(
                        module=module,
                        title=l_data['title'],
                        description=l_data.get('description', ''),
                        content=l_data['content'],
                        video_url=l_data.get('video_url', ''),
                        duration=l_data.get('duration', 15),
                        order=l_idx,
                        downloadable_resources=l_data.get('downloadable_resources', []),
                    )


def get_ordered_course_lessons(course: Course) -> list[Lesson]:
    return list(
        Lesson.objects.filter(module__course=course)
        .select_related('module')
        .order_by('module__order', 'order', 'id')
    )


def calculate_course_progress(student, course: Course) -> dict:
    """
    Dynamically calculate a student's progress in a course from LessonProgress records.
    Formula: (Completed Lessons / Total Lessons) * 100
    """
    lessons = get_ordered_course_lessons(course)
    total_lessons = len(lessons)
    lesson_ids = [l.id for l in lessons]

    progress_qs = LessonProgress.objects.filter(
        student=student,
        lesson_id__in=lesson_ids,
    ).select_related('lesson', 'lesson__module')

    completed_ids = {p.lesson_id for p in progress_qs if p.is_completed}
    completed_lessons = len(completed_ids)
    completion_percentage = (
        round((completed_lessons / total_lessons) * 100, 2) if total_lessons > 0 else 0.0
    )

    last_progress = progress_qs.order_by('-last_accessed_at').first()
    last_accessed_lesson = None
    if last_progress:
        last_accessed_lesson = {
            'id': last_progress.lesson_id,
            'title': last_progress.lesson.title,
            'module_id': last_progress.lesson.module_id,
            'module_title': last_progress.lesson.module.title,
            'last_accessed_at': last_progress.last_accessed_at,
        }

    # Determine next uncompleted lesson to resume seamlessly
    resume_lesson_id = None
    if last_progress and not last_progress.is_completed:
        resume_lesson_id = last_progress.lesson_id
    else:
        for l in lessons:
            if l.id not in completed_ids:
                resume_lesson_id = l.id
                break
        if resume_lesson_id is None and lessons:
            resume_lesson_id = last_progress.lesson_id if last_progress else lessons[0].id

    enrollment = Enrollment.objects.filter(student=student, course=course).first()
    if enrollment:
        if total_lessons > 0 and completed_lessons >= total_lessons:
            target_status = Enrollment.STATUS_COMPLETED
        elif completed_lessons > 0 or last_progress is not None:
            target_status = Enrollment.STATUS_IN_PROGRESS
        else:
            target_status = Enrollment.STATUS_ACTIVE

        if enrollment.status != target_status:
            enrollment.status = target_status
            enrollment.save(update_fields=['status'])

    return {
        'course_id': course.id,
        'course_title': course.title,
        'total_lessons': total_lessons,
        'completed_lessons': completed_lessons,
        'completion_percentage': completion_percentage,
        'status': enrollment.status if enrollment else None,
        'last_accessed_lesson': last_accessed_lesson,
        'resume_lesson_id': resume_lesson_id,
    }


def mark_lesson_completed(student, lesson: Lesson, completed: bool = True) -> dict:
    """Create or update LessonProgress idempotently and return updated course progress."""
    with transaction.atomic():
        progress, _ = LessonProgress.objects.get_or_create(
            student=student,
            lesson=lesson,
        )
        progress.is_completed = completed
        progress.completed_at = timezone.now() if completed else None
        progress.save(update_fields=['is_completed', 'completed_at', 'last_accessed_at'])

    course_progress = calculate_course_progress(student, lesson.module.course)
    return {
        'lesson_id': lesson.id,
        'is_completed': progress.is_completed,
        'completed_at': progress.completed_at,
        'course_progress': course_progress,
    }


def get_overall_learning_progress(student) -> dict:
    """Aggregate learning progress and course-linked quiz accuracy for the student."""
    enrollments = (
        Enrollment.objects.filter(student=student, course__is_published=True)
        .select_related('course')
        .order_by('-enrolled_at')
    )

    course_summaries = []
    total_lessons_completed = 0
    total_lessons_across_enrolled = 0
    completed_courses = 0
    in_progress_courses = 0

    completed_statuses = [QuizAttempt.STATUS_SUBMITTED, QuizAttempt.STATUS_EXPIRED]

    for enrollment in enrollments:
        course = enrollment.course
        prog = calculate_course_progress(student, course)
        total_lessons_completed += prog['completed_lessons']
        total_lessons_across_enrolled += prog['total_lessons']
        if prog['status'] == Enrollment.STATUS_COMPLETED:
            completed_courses += 1
        elif prog['status'] == Enrollment.STATUS_IN_PROGRESS:
            in_progress_courses += 1

        course_attempts = QuizAttempt.objects.filter(
            owner=student,
            quiz__course=course,
            status__in=completed_statuses,
        )
        quiz_count = course_attempts.count()
        avg_quiz_accuracy = (
            round(sum(a.accuracy for a in course_attempts) / quiz_count, 2)
            if quiz_count > 0
            else None
        )

        modules = course.modules.prefetch_related('lessons').order_by('order', 'id')
        completed_ids = set(
            LessonProgress.objects.filter(
                student=student,
                lesson__module__course=course,
                is_completed=True,
            ).values_list('lesson_id', flat=True)
        )
        milestones = []
        completed_modules = 0
        for mod in modules:
            mod_lessons = list(mod.lessons.all())
            mod_total = len(mod_lessons)
            mod_done = sum(1 for l in mod_lessons if l.id in completed_ids)
            mod_completed = mod_total > 0 and mod_done >= mod_total
            if mod_completed:
                completed_modules += 1
            milestones.append({
                'id': mod.id,
                'order': mod.order,
                'title': mod.title,
                'total_lessons': mod_total,
                'completed_lessons': mod_done,
                'is_completed': mod_completed,
            })

        course_summaries.append({
            **prog,
            'category': course.category,
            'difficulty': course.difficulty,
            'enrolled_at': enrollment.enrolled_at,
            'quiz_attempts_count': quiz_count,
            'average_quiz_accuracy': avg_quiz_accuracy,
            'completed_modules': completed_modules,
            'total_modules': len(milestones),
            'module_milestones': milestones,
        })

    overall_completion = (
        round((total_lessons_completed / total_lessons_across_enrolled) * 100, 2)
        if total_lessons_across_enrolled > 0
        else 0.0
    )

    return {
        'total_enrolled': len(course_summaries),
        'completed_courses': completed_courses,
        'in_progress_courses': in_progress_courses,
        'total_lessons_completed': total_lessons_completed,
        'total_lessons_across_enrolled': total_lessons_across_enrolled,
        'total_completed_modules': sum(c['completed_modules'] for c in course_summaries),
        'total_modules_across_enrolled': sum(c['total_modules'] for c in course_summaries),
        'overall_completion_percentage': overall_completion,
        'courses': course_summaries,
    }


CATEGORY_THUMBNAILS = {
    'Programming': 'https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=900&q=80',
    'Artificial Intelligence': 'https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=900&q=80',
    'Data Science': 'https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=900&q=80',
    'Web Development': 'https://images.unsplash.com/photo-1547658719-da2b51169166?auto=format&fit=crop&w=900&q=80',
    'Database Management': 'https://images.unsplash.com/photo-1544383835-bda2bc66a55d?auto=format&fit=crop&w=900&q=80',
}


def get_thumbnail_for_category(category: str) -> str:
    return CATEGORY_THUMBNAILS.get(category, CATEGORY_THUMBNAILS['Programming'])


def get_courses_progress_map(student, course_ids) -> dict:
    """Compute per-course progress & resume lesson ID in batch for course cards."""
    if not student or not getattr(student, 'is_authenticated', False) or not course_ids:
        return {}

    course_id_list = list(course_ids)
    lessons = list(
        Lesson.objects.filter(module__course_id__in=course_id_list)
        .select_related('module')
        .order_by('module__order', 'module__id', 'order', 'id')
    )
    lessons_by_course = {}
    lesson_ids = []
    for l in lessons:
        lessons_by_course.setdefault(l.module.course_id, []).append(l)
        lesson_ids.append(l.id)

    progress_rows = LessonProgress.objects.filter(
        student=student,
        lesson_id__in=lesson_ids,
    ).order_by('-last_accessed_at')

    completed_ids = set()
    last_by_course = {}
    for row in progress_rows:
        if row.is_completed:
            completed_ids.add(row.lesson_id)
        cid = row.lesson.module.course_id
        if cid not in last_by_course:
            last_by_course[cid] = row

    result = {}
    for cid in course_id_list:
        course_lessons = lessons_by_course.get(cid, [])
        total = len(course_lessons)
        completed = sum(1 for l in course_lessons if l.id in completed_ids)
        pct = round((completed / total) * 100, 2) if total > 0 else 0.0
        last_row = last_by_course.get(cid)
        resume_id = None
        if last_row and not last_row.is_completed:
            resume_id = last_row.lesson_id
        else:
            for l in course_lessons:
                if l.id not in completed_ids:
                    resume_id = l.id
                    break
            if resume_id is None and course_lessons:
                resume_id = last_row.lesson_id if last_row else course_lessons[0].id

        result[cid] = {
            'completed_lessons': completed,
            'total_lessons': total,
            'completion_percentage': pct,
            'resume_lesson_id': resume_id,
        }
    return result
