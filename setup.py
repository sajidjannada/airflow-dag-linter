from setuptools import setup, find_packages

setup(
    name="airflow-dag-linter",
    version="1.0.0",
    author="Sajid Jannada",
    author_email="sajid.jannada@gmail.com",
    description="Static analysis tool that catches common Airflow DAG mistakes before they hit production",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/sajidjannada/airflow-dag-linter",
    packages=find_packages(),
    python_requires=">=3.8",
    entry_points={
        # This is what creates the 'dag-lint' terminal command
        "console_scripts": [
            "dag-lint=dag_linter.cli:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Software Development :: Quality Assurance",
    ],
)