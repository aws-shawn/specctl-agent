"""
Setup configuration for specctl_agent package.
"""
from setuptools import setup, find_packages

with open("../requirements.txt") as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="specctl-agent",
    version="0.1.0",
    description="AI Agent for container orchestration transformations using Strands SDK",
    author="Specctl Team",
    author_email="team@specctl.io",
    license="Apache 2.0",
    packages=find_packages(exclude=["tests", "tests.*"]),
    install_requires=requirements,
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "specctl-agent=specctl_agent.agent:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
