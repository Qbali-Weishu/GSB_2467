from setuptools import setup, find_packages

setup(
    name="data_profiler",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "pandas>=1.5.0",
        "openpyxl>=3.0.0",
        "xlrd>=2.0.0",
    ],
    entry_points={
        "console_scripts": [
            "data-profiler=data_profiler.cli:main",
        ],
    },
    author="Data Profiler Team",
    description="A command-line tool for profiling CSV and Excel data files",
    python_requires=">=3.8",
)
