# Dockerfile for building Kivy Android APK
# THIS IS EXPERIMENTAL, NOT DEFINITIVE !
# PR are Welcome :D
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    build-essential \
    git \
    zip \
    unzip \
    openjdk-17-jdk \
    autoconf \
    libtool \
    pkg-config \
    zlib1g-dev \
    libncurses5-dev \
    libncursesw5-dev \
    cmake \
    libffi-dev \
    libssl-dev \
    ccache \
    curl \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Manually install Ant to avoid buildozer download issues
WORKDIR /opt
RUN wget https://archive.apache.org/dist/ant/binaries/apache-ant-1.10.14-bin.tar.gz && \
    tar -xf apache-ant-1.10.14-bin.tar.gz && \
    mv apache-ant-1.10.14 ant && \
    rm apache-ant-1.10.14-bin.tar.gz

# Set environment variables for Ant
ENV ANT_HOME=/opt/ant
ENV ANDROIDANT=/opt/ant
ENV PATH=${PATH}:${ANT_HOME}/bin

# Install buildozer
RUN pip3 install --upgrade pip setuptools && \
    pip3 install --upgrade buildozer cython

WORKDIR /app

CMD ["buildozer", "android", "debug"]
