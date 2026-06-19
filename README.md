# Fund Management System

A custom Odoo module for managing organizational funds, incoming fund records, allocations, requisitions, bill control, fund transfers, approval workflows, audit history, and basic security roles.

This project was developed as a trainee-level Odoo development assignment. The goal is to demonstrate understanding of Odoo module structure, business logic implementation, workflow control, balance validation, Docker-based setup, and clean project documentation.

---

## 1. Project Overview

The Fund Management System helps an organization track how money is received, assigned, requested, spent, transferred, and audited.

The main business objective is to prevent the same fund from being used more than once.

Example:

```text
Main Bank Account receives BDT 1,000,000
BDT 600,000 is allocated to Project A
Only BDT 400,000 remains available for future allocation
```

The system maintains separate balances for:

```text
Received fund
Unassigned balance
Allocated fund
Requisition hold
Approved but unspent amount
Spent amount
Incoming transfer
Outgoing transfer
Available project balance
```

---

## 2. Key Features

### 2.1 Fund Accounts

Create and manage fund accounts such as bank accounts, cash accounts, or other fund sources.

Tracked fields include:

```text
Total Received
Amount on Hold
Total Assigned
Total Spent
Available Unassigned Balance
```

---

### 2.2 Incoming Funds

Record incoming fund transactions into a fund account.

Features:

```text
Create incoming fund
Confirm incoming fund
Prevent duplicate transaction references for the same fund account
Automatically update fund account balance
Store transaction source and attachment
Create audit log after confirmation or cancellation
```

---

### 2.3 Project and Expense Head Balances

Create project or expense head balances where allocated funds can be assigned.

Tracked fields include:

```text
Total Allocated Fund
Available Fund
Requisition Hold
Transfer Hold
Approved but Unspent Amount
Total Spent Amount
Incoming Transfers
Outgoing Transfers
```

---

### 2.4 Fund Allocation

Allocate money from a fund account to a project or expense head.

Workflow:

```text
Draft
Submitted
GM Approved
Approved
Rejected
Cancelled
```

Business rules:

```text
Allocation amount must be greater than zero
Allocation amount cannot exceed available unassigned balance
Submitted allocations place the amount on hold
MD approval moves the amount from fund account to project or expense head
Rejected or cancelled allocations release the hold amount
```

---

### 2.5 Fund Requisition

Request money from an already allocated project or expense head.

Workflow:

```text
Draft
Submitted
GM Approved
Approved
Rejected
Cancelled
Closed
```

Business rules:

```text
Requested amount must be greater than zero
Requested amount cannot exceed available project or expense balance
Submitted requisitions place the amount on hold
MD approval moves the amount to approved but unspent
Approved requisitions become billable
Closing a requisition releases unused billable amount
```

---

### 2.6 Bill Control

Create and post bills only against approved requisitions.

Business rules:

```text
Bill must be linked to an approved requisition
Bill amount must be greater than zero
Bill amount cannot exceed remaining billable amount
Posting a bill reduces remaining billable amount
Posting a bill increases total spent amount
Fully billed requisitions are automatically closed
Posted bills cannot be cancelled directly
```

---

### 2.7 Fund Transfer

Transfer available funds between projects or expense heads.

Supported transfer types:

```text
Project to Project
Project to Expense Head
Expense Head to Project
Expense Head to Expense Head
```

Workflow:

```text
Draft
Submitted
GM Approved
Approved
Rejected
Cancelled
```

Business rules:

```text
Source and destination cannot be the same
Transfer amount must be greater than zero
Transfer amount cannot exceed source available balance
Source and destination currency must match
Submitted transfers place the source amount on hold
MD approval moves fund from source to destination
Rejected or cancelled transfers release the held amount
```

---

### 2.8 Audit Logs

The system records important financial and approval actions.

Audit logs include:

```text
Action date
User
Action type
Model name
Record name
Old status
New status
Amount
Related fund account
Related project or expense head
Related requisition
Related bill
Related transfer
Description
```

Logged actions include:

```text
Incoming fund confirmation
Incoming fund cancellation
Allocation submission
Allocation approval
Allocation rejection
Allocation cancellation
Requisition submission
Requisition approval
Requisition rejection
Requisition cancellation
Requisition closing
Bill posting
Bill cancellation
Transfer submission
Transfer approval
Transfer rejection
Transfer cancellation
```

---

### 2.9 Sequence Numbers

The system generates automatic reference numbers for important records.

Examples:

```text
IN-FUND-0001
ALLOC-0001
REQ-0001
BILL-0001
TRF-0001
```

Older test records may still show `New`, but all newly created records use the sequence system after module upgrade.

---

### 2.10 Security Groups

The module creates basic security groups:

```text
Fund User
Finance User
GM Approver
MD Approver
Fund Manager
```

The Administrator user is assigned Fund Manager access by default.

Current security scope:

```text
Fund Manager has full access
Finance User can manage incoming funds, bills, balances, and audit viewing
Fund User can create operational requests and transfers
GM Approver and MD Approver can access approval-related records
Audit logs are readable by relevant fund roles
```

Note: This version implements workflow-level approval steps and basic access control. Fine-grained button-level restrictions and advanced record rules can be added in a future version.

---

## 3. Technology Stack

```text
Odoo Community Edition 18
Python
XML
PostgreSQL
Docker
Docker Compose
VS Code
```

---

## 4. Project Structure

```text
FundFlow/
│
├── docker-compose.yml
├── README.md
├── config/
│   └── odoo.conf
│
└── addons/
    └── nn_fund_management/
        ├── __init__.py
        ├── __manifest__.py
        │
        ├── data/
        │   └── sequence.xml
        │
        ├── models/
        │   ├── __init__.py
        │   ├── audit_log.py
        │   ├── fund_account.py
        │   ├── incoming_fund.py
        │   ├── fund_balance.py
        │   ├── fund_allocation.py
        │   ├── fund_requisition.py
        │   ├── fund_bill.py
        │   └── fund_transfer.py
        │
        ├── security/
        │   ├── security.xml
        │   └── ir.model.access.csv
        │
        └── views/
            ├── menu.xml
            ├── fund_account_views.xml
            ├── incoming_fund_views.xml
            ├── fund_balance_views.xml
            ├── fund_allocation_views.xml
            ├── fund_requisition_views.xml
            ├── fund_bill_views.xml
            ├── fund_transfer_views.xml
            └── audit_log_views.xml
```

---

## 5. Prerequisites

Install the following software before running the project:

```text
Docker Desktop
VS Code
Git
```

Optional but useful:

```text
Python extension for VS Code
XML extension for VS Code
Docker extension for VS Code
```

---

## 6. How to Run the Project

### 6.1 Open the Project Folder

Open the project root folder in VS Code.

Example:

```text
C:\Users\robin\OneDrive\Desktop\FundFlow
```

The project root should contain:

```text
addons
config
docker-compose.yml
README.md
```

---

### 6.2 Start Docker Containers

Open VS Code terminal inside the project root and run:

```powershell
docker compose up -d
```

Check running containers:

```powershell
docker ps
```

Expected containers:

```text
fund_odoo
fund_db
```

---

### 6.3 Open Odoo

Open the browser:

```text
http://localhost:8069
```

---

### 6.4 Create Database

Use the following values:

```text
Master Password: admin
Database Name: nn_fund_management_db
Email: admin@example.com
Password: admin
Language: English
Country: Bangladesh
Demo Data: Unchecked
```

Click:

```text
Create database
```

---

### 6.5 Login Details

```text
Email: admin@example.com
Password: admin
```

---

### 6.6 Install the Module

Go to:

```text
Apps
```

Search:

```text
Fund Management System
```

Click:

```text
Activate
```

After installation, open:

```text
Fund Management
```

---

## 7. How to Upgrade the Module After Code Changes

Whenever Python, XML, security, or manifest files are changed, run:

```powershell
docker compose stop odoo
```

```powershell
docker compose run --rm odoo odoo -c /etc/odoo/odoo.conf -d nn_fund_management_db -u nn_fund_management --stop-after-init
```

```powershell
docker compose up -d
```

Then refresh the browser:

```text
CTRL + F5
```

---

## 8. Main Operating Workflow

Use this workflow to test the full system.

### Step 1: Create Fund Account

Go to:

```text
Fund Management → Operations → Fund Accounts
```

Create:

```text
Account Name: Main Bank Account
Account Type: Bank
Bank Name: Test Bank
Account Number: 123456789
Currency: BDT
```

---

### Step 2: Add Incoming Fund

Go to:

```text
Fund Management → Operations → Incoming Funds
```

Create:

```text
Fund Account: Main Bank Account
Amount: 1000000
Transaction Reference: TXN-001
Sender / Source: Test Donor
Description: Initial fund received for testing
```

Click:

```text
Save
Confirm
```

Expected result in Fund Account:

```text
Total Received: 1,000,000
Available Unassigned Balance: 1,000,000
```

---

### Step 3: Create Project A

Go to:

```text
Fund Management → Operations → Projects / Expense Heads
```

Create:

```text
Name: Project A
Type: Project
Currency: BDT
```

---

### Step 4: Allocate Fund to Project A

Go to:

```text
Fund Management → Operations → Fund Allocations
```

Create:

```text
Fund Account: Main Bank Account
Project / Expense Head: Project A
Amount: 600000
Purpose: Initial allocation for Project A
```

Click:

```text
Save
Submit
GM Approve
MD Approve
```

Expected result:

```text
Fund Account Total Assigned: 600,000
Fund Account Available Unassigned Balance: 400,000
Project A Total Allocated Fund: 600,000
Project A Available Fund: 600,000
```

---

### Step 5: Create Requisition

Go to:

```text
Fund Management → Operations → Fund Requisitions
```

Create:

```text
Project / Expense Head: Project A
Requested Amount: 150000
Purpose: Office equipment purchase for Project A
Required Date: Any future date
```

Click:

```text
Save
Submit
GM Approve
MD Approve
```

Expected result:

```text
Status: Approved
Remaining Billable Amount: 150,000
Project A Approved but Unspent Amount: 150,000
```

Do not click Close if the requisition will be used for a bill.

---

### Step 6: Create Bill

Go to:

```text
Fund Management → Operations → Fund Bills
```

Create:

```text
Approved Requisition: Select an approved requisition
Bill Amount: 80000
Vendor / Payee: Test Vendor
Description: Partial bill for office equipment purchase
```

Click:

```text
Save
Post Bill
```

Expected result:

```text
Bill Status: Posted
Requisition Remaining Billable Amount: 70,000
Project A Approved but Unspent Amount: 70,000
Project A Total Spent Amount: 80,000
```

---

### Step 7: Create Project B

Go to:

```text
Fund Management → Operations → Projects / Expense Heads
```

Create:

```text
Name: Project B
Type: Project
Currency: BDT
```

---

### Step 8: Transfer Fund

Go to:

```text
Fund Management → Operations → Fund Transfers
```

Create:

```text
Source Project / Expense Head: Project A
Destination Project / Expense Head: Project B
Transfer Amount: 50000
Reason: Transfer part of unused project fund to Project B
```

Click:

```text
Save
Submit
GM Approve
MD Approve
```

Expected result:

```text
Project A Outgoing Transfers: 50,000
Project B Incoming Transfers: 50,000
Project B Available Fund: 50,000
```

---

### Step 9: Check Audit Logs

Go to:

```text
Fund Management → Operations → Audit Logs
```

You should see logs for:

```text
Submitted
GM Approved
MD Approved
Confirmed
Posted
Cancelled
Closed
```

---

## 9. Validation and Error Handling

The system includes validation for important financial rules.

### Incoming Fund

```text
Amount must be greater than zero
Duplicate transaction reference is blocked for the same fund account
Confirmed incoming funds cannot be cancelled directly
```

### Fund Allocation

```text
Amount must be greater than zero
Amount cannot exceed available unassigned fund account balance
Submitted amount is placed on hold
Rejected or cancelled allocation releases held amount
```

### Fund Requisition

```text
Amount must be greater than zero
Amount cannot exceed project or expense head available balance
Approved requisition becomes billable
Closed requisition releases remaining unused billable amount
```

### Fund Bill

```text
Bill must be linked to an approved requisition
Bill amount cannot exceed remaining billable amount
Posted bills cannot be cancelled directly
```

### Fund Transfer

```text
Source and destination cannot be the same
Transfer amount must be greater than zero
Transfer amount cannot exceed source available balance
Currency must match between source and destination
```

---

## 10. Suggested Test Cases

### Test Case 1: Prevent Over Allocation

Try to allocate more than the fund account available unassigned balance.

Expected result:

```text
Allocation amount cannot exceed available unassigned balance.
```

---

### Test Case 2: Prevent Over Requisition

Try to request more than the project available balance.

Expected result:

```text
Requested amount cannot exceed the available project or expense balance.
```

---

### Test Case 3: Prevent Over Billing

Try to post a bill greater than the requisition remaining billable amount.

Expected result:

```text
Bill amount cannot exceed the requisition's remaining billable amount.
```

---

### Test Case 4: Prevent Over Transfer

Try to transfer more than the source project available balance.

Expected result:

```text
Transfer amount cannot exceed the source available balance.
```

---

### Test Case 5: Audit Trail

Submit, approve, post, cancel, or close records.

Expected result:

```text
A new audit log should be created with user, action, amount, old status, and new status.
```

---

## 11. Troubleshooting

### 11.1 Localhost Not Opening

Make sure Docker Desktop is running.

Then run:

```powershell
docker compose up -d
```

Check containers:

```powershell
docker ps
```

Expected:

```text
fund_odoo
fund_db
```

---

### 11.2 500 Internal Server Error

Check Odoo logs:

```powershell
docker compose logs odoo --tail=100
```

Common reasons:

```text
Wrong Python indentation
Wrong XML syntax
Missing field in view file
Wrong file order in __manifest__.py
Missing import in models/__init__.py
```

---

### 11.3 New Menu Not Showing

Upgrade the module:

```powershell
docker compose stop odoo
```

```powershell
docker compose run --rm odoo odoo -c /etc/odoo/odoo.conf -d nn_fund_management_db -u nn_fund_management --stop-after-init
```

```powershell
docker compose up -d
```

Then refresh:

```text
CTRL + F5
```

---

### 11.4 Custom Security Groups Not Showing

Activate Developer Mode:

```text
Settings → Activate the developer mode
```

Then check:

```text
Settings → Technical → Security → Groups
```

Search:

```text
Fund
```

Expected groups:

```text
Fund User
Finance User
GM Approver
MD Approver
Fund Manager
```

---

## 12. Important Developer Notes

### 12.1 Model Loading Order

The file `audit_log.py` contains the abstract audit mixin.

Because other models inherit from:

```python
"fund.audit.mixin"
```

`models/__init__.py` must import `audit_log` first:

```python
from . import audit_log
from . import fund_account
from . import incoming_fund
from . import fund_balance
from . import fund_allocation
from . import fund_requisition
from . import fund_bill
from . import fund_transfer
```

---

### 12.2 Manifest Loading Order

Security groups must load before access rights.

Correct order:

```python
"security/security.xml",
"security/ir.model.access.csv",
```

Sequence files should load before views:

```python
"data/sequence.xml",
```

---

### 12.3 Data Persistence

The Docker setup uses named volumes:

```text
fund_db_data
fund_odoo_data
```

This means the database should remain available even after stopping or restarting the containers.

To start again after shutting down the computer:

```powershell
docker compose up -d
```

Then open:

```text
http://localhost:8069
```

---

## 13. Assumptions

```text
The project is designed for a trainee-level assignment.
The focus is on clean workflow logic and core fund control.
Advanced accounting integration is outside the current scope.
Bank email automation is outside the current scope.
Multi-company advanced record rules are outside the current scope.
Strict button-level approval restrictions can be added in a future version.
```

---

## 14. Limitations and Future Improvements

Possible improvements:

```text
Strict role-based approval button restriction
Advanced record rules per user or department
Dashboard with fund summary cards
PDF report generation
Email notifications for approval requests
Bank statement import
Automatic attachment validation
Integration with Odoo Accounting
Detailed chatter messages for every workflow step
```

---

## 15. AI Usage Disclosure

AI tools were used to support planning, code structuring, debugging guidance, documentation drafting, and workflow explanation.

The implementation decisions, testing, local setup, and final validation were reviewed and executed by the candidate.

---

## 16. Author

```text
Tajwar Al Haque Robin
Trainee Software Developer Assignment
Fund Management System
```

---

## 17. Current Completion Status

Completed:

```text
Docker-based Odoo setup
Custom Odoo module structure
Fund Account management
Incoming Fund management
Fund Allocation workflow
Fund Requisition workflow
Bill Control
Fund Transfer
Security Groups
Audit Logs
Automatic Sequence Numbers
Validation rules
Basic documentation
```

The module is functional as a working MVP and can be extended further with stricter security, dashboards, reports, and integrations.
