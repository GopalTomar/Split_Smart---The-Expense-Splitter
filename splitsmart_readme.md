# SplitSmart - Expense Splitter Application

## Problem Description

SplitSmart is a command-line application designed to help groups of friends manage shared expenses and bills efficiently. The application allows users to create groups, add expenses with multiple split types, track debts between members, and settle outstanding balances.

## Features

### Core Functionality

**Users**
- Create new users with name and email attributes
- List all registered users
- Unique email-based identification system

**Groups**
- Create groups with unique names
- Add multiple members to groups
- List all created groups with member information
- Each group maintains independent debt records

**Expenses**
- Add expenses to groups by specifying payer, total amount, and description
- Support for three split types:
  - Equal split: Amount divided equally among all members
  - Percentage split: Custom percentage allocation for each member
  - Unequal split: Custom amount specification for each member
- Automatic debt calculation and updates
- Input validation for percentage totals (must equal 100%) and unequal amounts (must sum to total)

**Debt Tracking**
- Maintain comprehensive records of who owes whom within each group
- Automatic debt simplification to minimize number of transactions
- Circular debt netting (if A owes B and B owes A, net the difference)
- Real-time debt updates after each expense or settlement
- Display current debts after every transaction

**Settlement**
- Record payments between members to settle outstanding debts
- Validation to prevent overpayment beyond existing debt
- Automatic debt reduction and balance updates
- Display updated debts after settlement

**Menu-Based Interaction**
- Text-based interface with numbered menu options
- Continuous operation until user chooses to exit
- Exit confirmation prompt for safe termination

## Design Principles

This application is built following SOLID principles to ensure maintainability, extensibility, and clean architecture:

### Single Responsibility Principle (SRP)
Each class has one well-defined responsibility:
- `User`: Manages user identity and data
- `Group`: Manages group members and transactions
- `DebtManager`: Handles all debt calculations and simplification
- `UserService`: Manages user-related operations
- `GroupService`: Manages group-related operations
- `ExpenseService`: Manages expense creation and validation
- `SettlementService`: Manages settlement operations
- Controllers: Handle UI interactions for their respective domains

### Open/Closed Principle (OCP)
The application is open for extension but closed for modification:
- `SplitStrategy` abstract base class allows adding new split types without modifying existing code
- Three concrete strategies: `EqualSplit`, `PercentSplit`, `UnequalSplit`
- New split strategies can be added by extending `SplitStrategy`

### Liskov Substitution Principle (LSP)
Subclasses can substitute their base classes:
- `Transaction` base class defines contract for all transactions
- `Expenses` and `Settlement` are substitutable for `Transaction`
- All transactions implement the `apply()` method consistently

### Interface Segregation Principle (ISP)
Clients depend only on interfaces they use:
- `IUserRepository`: User storage operations
- `IGroupRepository`: Group storage operations
- `IDebtManager`: Debt management operations
- `IInputHandler`: Input operations
- `IOutputHandler`: Output operations
- `SplitStrategy`: Split calculation interface

### Dependency Inversion Principle (DIP)
High-level modules depend on abstractions, not concrete implementations:
- Services depend on repository interfaces, not concrete implementations
- `Group` depends on `IDebtManager` interface
- Controllers depend on service and handler interfaces
- Dependency injection used throughout the application

## Class Structure

### Domain Models
- `User`: Represents a user with name and email

### Split Strategies
- `SplitStrategy` (ABC): Interface for split calculation
- `EqualSplit`: Equal distribution strategy
- `PercentSplit`: Percentage-based distribution strategy
- `UnequalSplit`: Custom amount distribution strategy

### Transactions
- `Transaction` (ABC): Base class for all transactions
- `Expenses`: Represents an expense transaction
- `Settlement`: Represents a debt settlement transaction

### Core Components
- `Group`: Manages group members, expenses, and balances
- `DebtManager`: Handles debt calculations, simplification, and netting

### Repositories
- `IUserRepository` (ABC): User storage interface
- `InMemoryUserRepository`: In-memory user storage implementation
- `IGroupRepository` (ABC): Group storage interface
- `InMemoryGroupRepository`: In-memory group storage implementation

### Services
- `UserService`: User management business logic
- `GroupService`: Group management business logic
- `ExpenseService`: Expense management and validation logic
- `SettlementService`: Settlement management and validation logic

### Controllers
- `UserController`: Handles user-related UI interactions
- `GroupController`: Handles group-related UI interactions
- `ExpenseController`: Handles expense-related UI interactions
- `SettlementController`: Handles settlement-related UI interactions

### Input/Output Handlers
- `IInputHandler` (ABC): Input handling interface
- `ConsoleInputHandler`: Console input implementation
- `IOutputHandler` (ABC): Output handling interface
- `ConsoleOutputHandler`: Console output implementation

### Application
- `SplitSmartSystem`: Main application orchestrator with dependency injection

## How to Run

### Prerequisites
- Python 3.7 or higher

### Running the Application

1. Clone the repository:
```bash
git clone <repository-url>
cd splitsmart
```

2. Run the application:
```bash
python splitsmart.py
```

3. Follow the menu prompts to interact with the application

## User Interaction Flow

### Example Usage

1. **Add Users**
```
Enter choice: 1
Enter user name: Alice
Enter user email: alice@example.com
User 'Alice' added successfully!
```

2. **Create Group**
```
Enter choice: 3
Enter group name: Goa Trip
--- All Users ---
- Alice (alice@example.com)
- Bob (bob@example.com)
- Carol (carol@example.com)
Enter member emails (comma-separated): alice@example.com, bob@example.com, carol@example.com
Group 'Goa Trip' created successfully with 3 member(s).
```

3. **Add Expense**
```
Enter choice: 5
Enter group name: Goa Trip
Enter expense description: Dinner
Enter total amount: 2400
Group Members:
- Alice (alice@example.com)
- Bob (bob@example.com)
- Carol (carol@example.com)
Who paid? (enter email): bob@example.com
Split type (equal / percent / unequal): equal
Expense recorded successfully!

Current Debts:
- Alice owes Bob ₹800.0
- Carol owes Bob ₹800.0
```

4. **View Debts**
```
Enter choice: 6
Enter group name: Goa Trip
--- Debts for group: Goa Trip ---

Current Debts:
- Alice owes Bob ₹800.0
- Carol owes Bob ₹800.0
```

5. **Settle Up**
```
Enter choice: 7
Enter group name to settle debt in: Goa Trip
--- Debts for group: Goa Trip ---

Current Debts:
- Alice owes Bob ₹800.0
- Carol owes Bob ₹800.0

Who is paying (enter email)? alice@example.com
Who is being paid (enter email)? bob@example.com
Enter settlement amount: 800
Settlement recorded successfully!

Current Debts:
- Carol owes Bob ₹800.0
```

## Key Algorithms

### Debt Simplification Algorithm

The application implements a debt simplification algorithm that nets out circular debts between users:

1. **Add Debt**: When an expense is added, debts are calculated based on the split strategy
2. **Net Balances**: After each transaction, the system checks for circular debts
   - If User A owes User B and User B owes User A, calculate the net difference
   - Update balances to reflect only the net debt
3. **Result**: Minimizes the number of transactions needed to settle all debts

Example:
- If Alice owes Bob ₹500 and Bob owes Alice ₹200
- The system simplifies this to: Alice owes Bob ₹300

### Split Calculation Algorithms

**Equal Split**
```
share_per_person = total_amount / number_of_members
```

**Percentage Split**
```
share_per_person = total_amount × (percentage / 100)
Validation: sum of all percentages must equal 100%
```

**Unequal Split**
```
share_per_person = custom_amount_specified
Validation: sum of all custom amounts must equal total_amount
```

## Input Validation

The application includes comprehensive input validation:

1. **User Creation**: Checks for duplicate emails
2. **Group Creation**: Validates group name uniqueness and member existence
3. **Expense Addition**:
   - Validates payer is a group member
   - For percentage split: Ensures percentages sum to 100%
   - For unequal split: Ensures amounts sum to total expense
4. **Settlement**:
   - Validates both users are group members
   - Checks that debt exists between the users
   - Prevents overpayment beyond outstanding debt

## Error Handling

The application handles various error scenarios:

- Invalid menu choices
- Non-existent users or groups
- Invalid split configurations
- Settlement of non-existent debts
- Overpayment attempts
- Invalid numeric inputs

## Future Enhancements

Potential improvements for future versions:

1. **Data Persistence**: Save/Load functionality using JSON or database
2. **Multi-currency Support**: Handle expenses in different currencies
3. **Expense Categories**: Categorize expenses (food, transport, accommodation)
4. **Date Filtering**: Filter expenses by date range
5. **Export Reports**: Generate expense reports in PDF or CSV format
6. **Unequal Member Participation**: Allow subset of members in expenses
7. **Recurring Expenses**: Support for regular recurring expenses
8. **Audit Trail**: Complete history of all transactions

## Design Decisions

### Why Abstract Base Classes?
Using ABC (Abstract Base Classes) ensures that all implementations follow a consistent interface, making the code more maintainable and testable.

### Why Dependency Injection?
Dependency injection allows for easy testing and swapping of implementations without modifying existing code. For example, repositories can be easily switched from in-memory to database-backed.

### Why Separate Services and Controllers?
Separating business logic (services) from UI logic (controllers) ensures that core functionality can be reused with different interfaces (e.g., web interface, API).

### Why Three Split Strategies?
Different expense scenarios require different split methods. The strategy pattern allows easy addition of new split types without modifying existing code.

## Testing

While unit tests are not included in the current submission, the architecture supports easy testing:

- Services can be tested independently with mock repositories
- Split strategies can be tested in isolation
- Debt manager logic can be verified with specific test cases
- Controllers can be tested with mock services and handlers

## License

This project is created for educational purposes as part of an object-oriented programming assignment.

## Author

Submitted as Assignment 1: SplitSmart, the Expense Splitter