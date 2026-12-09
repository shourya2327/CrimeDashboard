-- Smart Crime Data Visualization Dashboard (#94)
-- MySQL Database Schema

CREATE DATABASE IF NOT EXISTS smart_crime_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smart_crime_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role ENUM('Citizen', 'Police', 'Analyst', 'Administrator') NOT NULL DEFAULT 'Analyst',
    department VARCHAR(120) DEFAULT 'Crime Analytics Division',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crime_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    incident_date DATE NOT NULL,
    year INT NOT NULL,
    month INT NOT NULL,
    state VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL,
    category VARCHAR(80) NOT NULL,
    crime_count INT NOT NULL DEFAULT 1,
    severity ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL DEFAULT 'Medium',
    clearance_rate DECIMAL(5, 2) NOT NULL DEFAULT 60.00,
    status VARCHAR(60) NOT NULL DEFAULT 'Under Investigation',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_state_city (state, city),
    INDEX idx_year_month (year, month),
    INDEX idx_category (category)
);

CREATE TABLE IF NOT EXISTS upload_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    uploaded_by VARCHAR(160) NOT NULL,
    rows_imported INT NOT NULL DEFAULT 0,
    status VARCHAR(40) NOT NULL DEFAULT 'Completed',
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prediction_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    requested_by VARCHAR(160) NOT NULL,
    state VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    target_year INT NOT NULL,
    target_month INT NOT NULL,
    category VARCHAR(80) NOT NULL,
    predicted_count DECIMAL(10, 2) NOT NULL,
    risk_level VARCHAR(30) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
