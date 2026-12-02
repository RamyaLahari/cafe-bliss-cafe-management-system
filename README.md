# Cafe Bliss – Cafe Management System

## Project Overview
Cafe Bliss is a full-stack web application designed to simplify cafe operations and customer order management. It provides an interface for customers to browse menu items and place orders, while administrators can manage menu items and monitor customer orders.

## Technologies Used
- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask
- **Database:** MySQL
- **Database Connectivity:** MySQL Connector

## Key Features

### Customer Module
- Browse menu items by category.
- Add products to the shopping cart.
- Update item quantities and remove products.
- Place orders with Dine-in or Takeaway options.
- View order confirmation.

### Admin Module
- Secure administrator login.
- Dashboard with order and customer statistics.
- Add, edit, view and delete menu items.
- View customer orders.
- Update order statuses.

## Database Design
The application uses MySQL with the following main tables:
- admin
- menu
- customers
- orders
- order_items

## How to Run the Project

1. Clone the repository.
2. Install Python and MySQL.
3. Create and activate a virtual environment.
4. Install dependencies:

   `pip install -r requirements.txt`

5. Create the `cafe_management` database and configure the database connection using your local environment variables.
6. Run the application:

   `python app.py`

7. Open `http://127.0.0.1:5001/` in your browser.

## Learning Outcomes
- Full-stack web application development.
- Flask routing and backend integration.
- MySQL database connectivity and relational database design.
- CRUD operations and session management.
- Form handling and order processing.