# FoodFusion – Advanced DBMS Project

**A Food Delivery Analytics Platform using PostgreSQL, Python and PySpark**

## 1. Project Overview

FoodFusion is an Advanced Database Management System project designed to manage food delivery data and perform business analytics.

The project uses PostgreSQL as its operational database and data warehouse, while Python and PySpark handle data extraction, transformation, integration, and analytical processing.

The main objective is to demonstrate advanced database concepts, data warehousing, ETL processing, query optimization, and business intelligence through a practical food delivery scenario.

## 2. Technologies Used

| Technology | Purpose |
|---|---|
| PostgreSQL | Operational database and data warehouse |
| Python | Database connectivity and ETL orchestration |
| PySpark | Data transformation and analytical processing |
| Psycopg | Python connectivity with PostgreSQL |
| JDBC | Connectivity between Spark and PostgreSQL |
| SQL | Database design, queries, functions, procedures and triggers |
| pgAdmin | PostgreSQL database management |

## 3. System Architecture

FoodFusion follows an ETL-based data warehouse architecture.

```text
PostgreSQL Operational Database
              |
              v
       Python / Psycopg
              |
              v
        PySpark (Local Mode)
       Extract and Transform
              |
              v
       Staging Table
       Data Validation
              |
              v
    PostgreSQL Data Warehouse
              |
              v
         Star Schema
              |
              v
       Analytical SQL Queries
```

### Architecture Components

- **Operational Database:** Stores customers, restaurants, orders, payments, delivery assignments, and other transactional records.
- **Python:** Manages database connectivity and coordinates ETL operations.
- **PySpark:** Performs data transformations, joins, and data validation in local mode.
- **Staging Table:** Temporarily stores transformed records before final loading.
- **Data Warehouse:** Stores analytical data using a Star Schema.
- **Analytical Queries:** Generate business insights from warehouse data.

## 4. Database Design

### Operational Database

The operational database uses a relational structure to manage daily food delivery operations.

Main tables include:

- Customers
- Addresses
- Restaurants
- Categories
- Menu Items
- Orders
- Order Items
- Payments
- Delivery Partners
- Delivery Assignments
- Coupons
- Reviews
- Order Status History

### Data Warehouse

The warehouse follows a Star Schema consisting of:

**Fact Table:**
- `fact_orders`

**Dimension Tables:**
- `dim_customer`
- `dim_restaurant`
- `dim_date`
- `dim_order_status`

The fact table stores order-related measurements and references the dimension tables through surrogate keys.

## 5. ETL Process

FoodFusion implements an ETL pipeline:

1. **Extract:** Retrieves operational orders and dimension data from PostgreSQL.
2. **Transform:** Uses PySpark to convert data types, join dimension tables, map surrogate keys, select required columns, and validate records.
3. **Load:** Writes transformed records into a staging table and then loads them into the final fact table using an UPSERT operation.

The ETL pipeline also performs record-count, duplicate, key, and amount validation.

## 6. Key Features

- Relational database design using PostgreSQL.
- Operational database with primary and foreign key constraints.
- Database normalization.
- SQL functions, stored procedures, and triggers.
- Transaction management and ACID properties.
- Indexing and query performance analysis using EXPLAIN ANALYZE.
- ETL pipeline using Python and PySpark.
- Star Schema-based data warehouse.
- Customer behavior analytics.
- Restaurant revenue and performance analytics.
- Monthly sales and city-wise analytics.
- Delivery performance analytics.
- Data validation and consistency checks.
- Database backup and restoration.

## 7. Project Structure

```text
FoodFusion/
│
├── Drivers/
│
├── python/
│   ├── Extract_Records/
│   ├── Generate_Records/
│   ├── Postgres_Connector/
│   ├── spark_analytics/
│   ├── validate_warehouse.py
│   └── warehouse_etl.py
│
├── SQL/
│   ├── Analytical_SQL_Queries/
│   ├── operational_db_schema.sql
│   └── warehouse_schema.sql
│
├── data/
│   ├── city_sales_data.csv
│   ├── customer_orders.csv
│   ├── delivery_assignment.csv
│   ├── orders.csv
│   └── restaurant.csv
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 8. Installation and Setup

### Prerequisites

- Python 3.12
- PostgreSQL
- Java JDK 17
- Git
- Required Python packages listed in `requirements.txt`

### Step 1: Clone the Repository

```bash
git clone https://github.com/alokkhatri9470-coder/FoodFusion-Advanced-DBMS.git
cd FoodFusion-Advanced-DBMS
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Database Connection

Create a `.env` file in the project root using `.env.example` as a reference.

Enter your local PostgreSQL connection details.

**Never upload your actual `.env` file or database credentials to GitHub.**

### Step 5: Set Up PostgreSQL

1. Create the `foodfusion` database.
2. Execute `SQL/operational_db_schema.sql`.
3. Populate the operational database with generated records.
4. Create the warehouse schema using `SQL/warehouse_schema.sql`.

### Step 6: Run the ETL Pipeline

```bash
python python/warehouse_etl.py
```

### Step 7: Validate Warehouse Data

```bash
python python/validate_warehouse.py
```

**Note:** Configure the PostgreSQL JDBC driver path and database connection settings according to your local environment before running the pipeline.

## 9. Dataset

The project includes synthetically generated CSV datasets for testing, data extraction, and analytical processing.

These datasets are intended for academic and demonstration purposes and do not represent actual customer transactions.

## 10. Backup and Recovery

Database backup and restoration were tested using PostgreSQL and pgAdmin.

A separate test database was used to verify the restored database and compare selected table record counts.

## 11. Project Objectives

- Apply advanced DBMS concepts in a practical project.
- Design and manage a relational operational database.
- Implement an ETL pipeline.
- Develop a dimensional data warehouse.
- Perform analytical queries and business reporting.
- Evaluate database performance through indexing and query execution plans.
- Demonstrate database backup and recovery.

## 12. Future Improvements

- Automated and scheduled ETL execution.
- Interactive analytics dashboard.
- Incremental data loading.
- Advanced reporting and visualization.

## 13. Author

**Project:** FoodFusion – Advanced DBMS

**Course:** Advanced Database Management Systems

**Purpose:** Academic Project

---

*FoodFusion demonstrates the integration of relational database management, data warehousing, ETL processing, and business analytics in a food delivery domain.*

### PostgreSQL JDBC Driver

FoodFusion uses PostgreSQL JDBC Driver 42.7.15
for Spark database connectivity.

Download it from:
https://jdbc.postgresql.org/download/