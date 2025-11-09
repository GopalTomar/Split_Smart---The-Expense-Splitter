"""
SplitSmart - Expense Splitter Application
A command-line application for managing shared expenses among groups of friends.
Refactored to follow SOLID principles:
- Single Responsibility Principle (SRP)
- Open/Closed Principle (OCP)
- Liskov Substitution Principle (LSP)
- Interface Segregation Principle (ISP)
- Dependency Inversion Principle (DIP)

FIXES APPLIED:
1. Settlement now properly updates debts.
2. Input validation for percent and unequal splits.
3. Debt simplification/netting between users.
4. Overpayment validation in settlements.

ENHANCEMENTS ADDED:
1. Added "List Users" and "List Groups" functionality.
2. Debts are now displayed automatically after an expense or settlement.
3. Added an exit confirmation prompt.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Optional, Protocol


# ============================================================================
# INTERFACES - Following Interface Segregation Principle (ISP)
# ============================================================================

class SplitStrategy(ABC):
    """
    Interface for split calculation strategies.
    Follows OCP: Open for extension (new strategies), closed for modification.
    """

    @abstractmethod
    def cal_shares(self, amount: float, involved: List['User'], details: Dict = None) -> Dict['User', float]:
        """Calculate how much each user should pay."""
        pass


class IDebtManager(ABC):
    """
    Interface for debt management operations.
    Separates debt logic from transaction logic (ISP).
    """

    @abstractmethod
    def add_debt(self, balances: Dict['User', Dict['User', float]],
                 debtor: 'User', creditor: 'User', amount: float):
        """Add debt between two users."""
        pass

    @abstractmethod
    def simplify_debts(self, balances: Dict['User', Dict['User', float]],
                         debtor: 'User', creditor: 'User', amount: float):
        """Simplify/reduce debt between two users."""
        pass

    @abstractmethod
    def get_summary(self, balances: Dict['User', Dict['User', float]]) -> List[tuple]:
        """Get summary of all debts."""
        pass

    @abstractmethod
    def net_balances(self, balances: Dict['User', Dict['User', float]]):
        """Net out circular debts between users."""
        pass


class IUserRepository(ABC):
    """
    Interface for user storage operations.
    Follows DIP: High-level code depends on abstraction, not concrete implementation.
    """

    @abstractmethod
    def add(self, user: 'User') -> bool:
        """Add a user to the repository."""
        pass

    @abstractmethod
    def get_by_email(self, email: str) -> Optional['User']:
        """Retrieve user by email."""
        pass
    
    @abstractmethod
    def get_all(self) -> List['User']:
        """Retrieve all users."""
        pass

    @abstractmethod
    def exists(self, email: str) -> bool:
        """Check if user exists."""
        pass


class IGroupRepository(ABC):
    """Interface for group storage operations."""

    @abstractmethod
    def add(self, group: 'Group') -> bool:
        """Add a group to the repository."""
        pass

    @abstractmethod
    def get_by_name(self, name: str) -> Optional['Group']:
        """Retrieve group by name."""
        pass

    @abstractmethod
    def get_all(self) -> List['Group']:
        """Retrieve all groups."""
        pass

    @abstractmethod
    def exists(self, name: str) -> bool:
        """Check if group exists."""
        pass


class IInputHandler(ABC):
    """Interface for handling user input (ISP)."""

    @abstractmethod
    def get_input(self, prompt: str) -> str:
        """Get string input from user."""
        pass

    @abstractmethod
    def get_float_input(self, prompt: str) -> float:
        """Get float input from user."""
        pass


class IOutputHandler(ABC):
    """Interface for handling output display (ISP)."""

    @abstractmethod
    def display(self, message: str):
        """Display a message."""
        pass

    @abstractmethod
    def display_debts(self, debts: List[tuple]):
        """Display list of debts."""
        pass


# ============================================================================
# DOMAIN MODELS - Single Responsibility Principle (SRP)
# ============================================================================

class User:
    """
    Represents a user.
    SRP: Only responsible for user data and identity.
    """

    def __init__(self, name: str, email: str):
        self._name = name
        self._email = email

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> str:
        return self._email

    def get_info(self) -> Dict[str, str]:
        """Get user information."""
        return {"name": self._name, "email": self._email}

    def __repr__(self):
        return f"User({self.name})"

    def __eq__(self, other):
        return isinstance(other, User) and self.email == other.email

    def __hash__(self):
        return hash(self.email)


# ============================================================================
# SPLIT STRATEGIES - Open/Closed Principle (OCP)
# ============================================================================

class EqualSplit(SplitStrategy):
    """Equal split strategy. Can add new strategies without modifying existing code."""

    def cal_shares(self, amount: float, involved: List[User], details: Dict = None) -> Dict[User, float]:
        share = amount / len(involved)
        return {user: share for user in involved}


class PercentSplit(SplitStrategy):
    """Percentage-based split strategy."""

    def cal_shares(self, amount: float, involved: List[User], details: Dict = None) -> Dict[User, float]:
        percentages = details.get('percentages', {}) if details else {}
        return {user: amount * (percentages.get(user, 0) / 100) for user in involved}


class UnequalSplit(SplitStrategy):
    """Custom amount split strategy."""

    def cal_shares(self, amount: float, involved: List[User], details: Dict = None) -> Dict[User, float]:
        shares = details.get('shares', {}) if details else {}
        return {user: shares.get(user, 0) for user in involved}


# ============================================================================
# BALANCE MANAGER - Single Responsibility Principle (SRP)
# ============================================================================

class DebtManager(IDebtManager):
    """
    Manages debt calculations and updates.
    SRP: Only responsible for debt operations.
    FIX: Added net_balances method to simplify circular debts.
    """

    def add_debt(self, balances: Dict[User, Dict[User, float]],
                 debtor: User, creditor: User, amount: float):
        """Add debt from debtor to creditor."""
        balances.setdefault(debtor, {})
        balances[debtor].setdefault(creditor, 0)
        balances[debtor][creditor] += amount

    def simplify_debts(self, balances: Dict[User, Dict[User, float]],
                         debtor: User, creditor: User, amount: float):
        """Simplify/reduce debt from debtor to creditor."""
        if debtor in balances and creditor in balances[debtor]:
            balances[debtor][creditor] -= amount
            if balances[debtor][creditor] <= 0.01:
                del balances[debtor][creditor]
            if not balances[debtor]:
                del balances[debtor]

    def net_balances(self, balances: Dict[User, Dict[User, float]]):
        """
        FIX: Net out circular debts between users.
        If A owes B and B owes A, compute net difference.
        """
        users = set(balances.keys())
        for creditor_map in balances.values():
            users.update(creditor_map.keys())
        
        user_list = list(users)
        for i in range(len(user_list)):
            for j in range(i + 1, len(user_list)):
                user_a = user_list[i]
                user_b = user_list[j]

                debt_a_to_b = balances.get(user_a, {}).get(user_b, 0)
                debt_b_to_a = balances.get(user_b, {}).get(user_a, 0)

                if debt_a_to_b > 0 and debt_b_to_a > 0:
                    if debt_a_to_b > debt_b_to_a:
                        self.add_debt(balances, user_a, user_b, -debt_b_to_a)
                        self.simplify_debts(balances, user_b, user_a, debt_b_to_a)
                    else:
                        self.add_debt(balances, user_b, user_a, -debt_a_to_b)
                        self.simplify_debts(balances, user_a, user_b, debt_a_to_b)

    def get_summary(self, balances: Dict[User, Dict[User, float]]) -> List[tuple]:
        """Get summary of all debts."""
        debts = []
        for debtor, creditors in balances.items():
            for creditor, amount in creditors.items():
                if amount > 0.01:
                    debts.append((debtor, creditor, round(amount, 2)))
        return debts


# ============================================================================
# TRANSACTIONS - Liskov Substitution Principle (LSP)
# ============================================================================

class Transaction(ABC):
    """
    Base transaction class.
    LSP: All subclasses can be used interchangeably.
    """

    def __init__(self, description: str, amount: float, payer: User, involved_members: List[User]):
        self._description = description
        self._amount = amount
        self._payer = payer
        self._involved_members = involved_members
        self._timestamp = datetime.now()

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def payer(self) -> User:
        return self._payer

    @property
    def involved_members(self) -> List[User]:
        return self._involved_members

    @abstractmethod
    def apply(self, balances: Dict[User, Dict[User, float]], debt_manager: IDebtManager):
        """Apply transaction to balances. LSP: All subclasses must implement."""
        pass


class Expenses(Transaction):
    """
    Expense transaction.
    LSP: Can substitute Transaction without breaking functionality.
    DIP: Depends on SplitStrategy abstraction, not concrete implementation.
    """

    def __init__(self, description: str, amount: float, payer: User,
                 involved_members: List[User], split_strategy: SplitStrategy, details: Dict = None):
        super().__init__(description, amount, payer, involved_members)
        self._split_strategy = split_strategy
        self._details = details or {}

    def cal_shares(self) -> Dict[User, float]:
        """Calculate shares for all participants."""
        return self._split_strategy.cal_shares(self.amount, self.involved_members, self._details)

    def update_group_debts(self, balances: Dict[User, Dict[User, float]], debt_manager: IDebtManager):
        """Update group debts based on this expense."""
        shares = self.cal_shares()

        for user, share in shares.items():
            if user != self.payer and share > 0:
                debt_manager.add_debt(balances, user, self.payer, share)

        debt_manager.net_balances(balances)

    def apply(self, balances: Dict[User, Dict[User, float]], debt_manager: IDebtManager):
        """Apply expense by calculating shares and updating balances."""
        self.update_group_debts(balances, debt_manager)


class Settlement(Transaction):
    """
    Settlement transaction.
    LSP: Can substitute Transaction without breaking functionality.
    FIX: Now properly updates balances.
    """

    def __init__(self, description: str, amount: float, payer: User, payee: User):
        super().__init__(description, amount, payer, [payer, payee])
        self._payee = payee

    @property
    def payee(self) -> User:
        return self._payee

    def apply(self, balances: Dict[User, Dict[User, float]], debt_manager: IDebtManager):
        """
        FIX: Apply settlement by reducing debt and netting balances.
        """
        debt_manager.simplify_debts(balances, self.payer, self.payee, self.amount)
        debt_manager.net_balances(balances)


# ============================================================================
# GROUP - Single Responsibility Principle (SRP)
# ============================================================================

class Group:
    """
    Represents a group of users.
    SRP: Only responsible for group data and member management.
    DIP: Depends on IDebtManager abstraction.
    """

    def __init__(self, name: str, debt_manager: IDebtManager):
        self._name = name
        self._members: List[User] = []
        self._expenses: List[Transaction] = []
        self._balances: Dict[User, Dict[User, float]] = {}
        self._debt_manager = debt_manager

    @property
    def name(self) -> str:
        return self._name

    @property
    def members(self) -> List[User]:
        return self._members.copy()

    def add_member(self, user: User):
        """Add a member to the group."""
        if user not in self._members:
            self._members.append(user)

    def add_exp(self, transaction: Transaction):
        """Add and apply an expense."""
        self._expenses.append(transaction)
        transaction.apply(self._balances, self._debt_manager)

    def get_balance_summary(self) -> List[tuple]:
        """Get balance summary of all debts."""
        return self._debt_manager.get_summary(self._balances)

    def get_debt_between(self, user_a: User, user_b: User) -> float:
        """FIX: Get debt amount between two users (user_a owes user_b)."""
        return self._balances.get(user_a, {}).get(user_b, 0)


# ============================================================================
# REPOSITORIES - Single Responsibility Principle (SRP)
# ============================================================================

class InMemoryUserRepository(IUserRepository):
    """
    In-memory user storage.
    SRP: Only responsible for user storage operations.
    """

    def __init__(self):
        self._users: Dict[str, User] = {}

    def add(self, user: User) -> bool:
        if user.email in self._users:
            return False
        self._users[user.email] = user
        return True

    def get_by_email(self, email: str) -> Optional[User]:
        return self._users.get(email)
    
    def get_all(self) -> List[User]:
        return list(self._users.values())

    def exists(self, email: str) -> bool:
        return email in self._users


class InMemoryGroupRepository(IGroupRepository):
    """
    In-memory group storage.
    SRP: Only responsible for group storage operations.
    """

    def __init__(self):
        self._groups: Dict[str, Group] = {}

    def add(self, group: Group) -> bool:
        if group.name in self._groups:
            return False
        self._groups[group.name] = group
        return True

    def get_by_name(self, name: str) -> Optional[Group]:
        return self._groups.get(name)

    def get_all(self) -> List[Group]:
        return list(self._groups.values())

    def exists(self, name: str) -> bool:
        return name in self._groups


# ============================================================================
# INPUT/OUTPUT HANDLERS - Single Responsibility Principle (SRP)
# ============================================================================

class ConsoleInputHandler(IInputHandler):
    """
    Console input handler.
    SRP: Only responsible for getting user input.
    """

    def get_input(self, prompt: str) -> str:
        return input(prompt).strip()

    def get_float_input(self, prompt: str) -> float:
        while True:
            try:
                return float(self.get_input(prompt))
            except ValueError:
                print("Invalid input. Please enter a number.")


class ConsoleOutputHandler(IOutputHandler):
    """
    Console output handler.
    SRP: Only responsible for displaying output.
    """

    def display(self, message: str):
        print(message)

    def display_debts(self, debts: List[tuple]):
        if not debts:
            self.display("No outstanding debts in this group!")
            return

        self.display("\nCurrent Debts:")
        for debtor, creditor, amount in debts:
            self.display(f"- {debtor.name} owes {creditor.name} ₹{amount}")


# ============================================================================
# USE CASES / SERVICES - Single Responsibility Principle (SRP)
# ============================================================================

class UserService:
    """
    User management service.
    SRP: Only handles user-related operations.
    DIP: Depends on IUserRepository abstraction.
    """

    def __init__(self, user_repository: IUserRepository):
        self._user_repository = user_repository

    def create_user(self, name: str, email: str) -> Optional[User]:
        if not name or not email:
            return None
        if self._user_repository.exists(email):
            return None

        user = User(name, email)
        if self._user_repository.add(user):
            return user
        return None

    def get_user(self, email: str) -> Optional[User]:
        return self._user_repository.get_by_email(email)
    
    def get_all_users(self) -> List[User]:
        return self._user_repository.get_all()


class GroupService:
    """
    Group management service.
    SRP: Only handles group-related operations.
    DIP: Depends on abstractions.
    """

    def __init__(self, group_repository: IGroupRepository,
                 user_repository: IUserRepository, debt_manager: IDebtManager):
        self._group_repository = group_repository
        self._user_repository = user_repository
        self._debt_manager = debt_manager

    def create_group(self, name: str, member_emails: List[str]) -> Optional[Group]:
        if not name or self._group_repository.exists(name):
            return None

        group = Group(name, self._debt_manager)
        members_added = 0
        for email in member_emails:
            user = self._user_repository.get_by_email(email)
            if user:
                group.add_member(user)
                members_added += 1
        
        if members_added == 0:
            return None

        if self._group_repository.add(group):
            return group
        return None

    def get_group(self, name: str) -> Optional[Group]:
        return self._group_repository.get_by_name(name)
    
    def get_all_groups(self) -> List[Group]:
        return self._group_repository.get_all()


class ExpenseService:
    """
    Expense management service.
    SRP: Only handles expense-related operations.
    FIX: Added validation for percent and unequal splits.
    """

    def __init__(self):
        self._strategies = {
            'equal': EqualSplit(),
            'percent': PercentSplit(),
            'unequal': UnequalSplit()
        }

    def validate_split_details(self, split_type: str, amount: float,
                               details: Dict) -> tuple[bool, str]:
        """
        FIX: Validate split details before creating expense.
        """
        if split_type == 'percent':
            percentages = details.get('percentages', {})
            total_percent = sum(percentages.values())
            if abs(total_percent - 100) > 0.01:
                return False, f"Error: Percentages must total 100%. Current total: {total_percent}%"

        elif split_type == 'unequal':
            shares = details.get('shares', {})
            total_shares = sum(shares.values())
            if abs(total_shares - amount) > 0.01:
                return False, f"Error: Individual amounts must sum to total expense. Expected: ₹{amount}, Got: ₹{total_shares}"

        return True, ""

    def add_expense(self, group: Group, description: str, amount: float,
                    payer: User, split_type: str, involved: List[User], details: Dict = None) -> tuple[bool, str]:
        """
        Add an expense to a group.
        """
        strategy = self._strategies.get(split_type)
        if not strategy:
            return False, "Invalid split type!"

        if details and split_type in ['percent', 'unequal']:
            is_valid, error_msg = self.validate_split_details(split_type, amount, details)
            if not is_valid:
                return False, error_msg

        expense = Expenses(description, amount, payer, involved, strategy, details)
        group.add_exp(expense)
        return True, "Expense recorded successfully!"


class SettlementService:
    """
    Settlement management service.
    SRP: Only handles settlement operations.
    FIX: Added validation to prevent overpayment.
    """

    def settle_debt(self, group: Group, payer: User, payee: User, amount: float) -> tuple[bool, str]:
        """
        Record a settlement between two users.
        """
        current_debt = group.get_debt_between(payer, payee)

        if current_debt < 0.01:
            return False, f"Error: {payer.name} does not owe {payee.name} any money in this group."

        if amount > current_debt:
            return False, f"Error: Settlement amount (₹{amount}) exceeds outstanding debt (₹{round(current_debt, 2)})."

        settlement = Settlement("Settlement", amount, payer, payee)
        group.add_exp(settlement)
        return True, "Settlement recorded successfully!"


# ============================================================================
# CONTROLLERS - Single Responsibility Principle (SRP)
# ============================================================================

class UserController:
    """
    Handles user-related UI interactions.
    """

    def __init__(self, user_service: UserService,
                 input_handler: IInputHandler, output_handler: IOutputHandler):
        self._user_service = user_service
        self._input = input_handler
        self._output = output_handler

    def add_user(self):
        self._output.display("\n--- Add New User ---")
        name = self._input.get_input("Enter user name: ")
        email = self._input.get_input("Enter user email: ")

        user = self._user_service.create_user(name, email)
        if user:
            self._output.display(f"User '{name}' added successfully!")
        else:
            self._output.display("Error: User with this email already exists or invalid input.")
            
    def list_users(self):
        self._output.display("\n--- All Users ---")
        users = self._user_service.get_all_users()
        if not users:
            self._output.display("No users have been added yet.")
            return
        for user in users:
            self._output.display(f"- {user.name} ({user.email})")


class GroupController:
    """
    Handles group-related UI interactions.
    """

    def __init__(self, group_service: GroupService, user_service: UserService,
                 input_handler: IInputHandler, output_handler: IOutputHandler):
        self._group_service = group_service
        self._user_service = user_service
        self._input = input_handler
        self._output = output_handler

    def create_group(self):
        self._output.display("\n--- Create New Group ---")
        group_name = self._input.get_input("Enter group name: ")
        if not group_name:
            self._output.display("Group name cannot be empty.")
            return
            
        UserController(self._user_service, self._input, self._output).list_users()
        members_input = self._input.get_input("Enter member emails (comma-separated): ")
        member_emails = [email.strip() for email in members_input.split(',')]

        group = self._group_service.create_group(group_name, member_emails)
        if group:
            self._output.display(f"Group '{group_name}' created successfully with {len(group.members)} member(s).")
        else:
            self._output.display("Error: Failed to create group. It may already exist or no valid members were found.")

    def view_debts(self, group_name: str = None):
        self._output.display("\n--- View Group Debts ---")
        if not group_name:
            group_name = self._input.get_input("Enter group name: ")
        group = self._group_service.get_group(group_name)

        if not group:
            self._output.display("Group not found!")
            return
        
        self._output.display(f"--- Debts for group: {group.name} ---")
        debts = group.get_balance_summary()
        self._output.display_debts(debts)
        
    def list_groups(self):
        self._output.display("\n--- All Groups ---")
        groups = self._group_service.get_all_groups()
        if not groups:
            self._output.display("No groups have been created yet.")
            return
        for group in groups:
            member_names = ", ".join([member.name for member in group.members])
            self._output.display(f"- {group.name} (Members: {member_names})")


class ExpenseController:
    """
    Handles expense-related UI interactions.
    """

    def __init__(self, group_service: GroupService, user_service: UserService,
                 expense_service: ExpenseService, input_handler: IInputHandler,
                 output_handler: IOutputHandler):
        self._group_service = group_service
        self._user_service = user_service
        self._expense_service = expense_service
        self._input = input_handler
        self._output = output_handler

    def add_expense(self):
        self._output.display("\n--- Add Expense ---")
        group_name = self._input.get_input("Enter group name: ")
        group = self._group_service.get_group(group_name)

        if not group:
            self._output.display("Group not found!")
            return

        description = self._input.get_input("Enter expense description: ")
        amount = self._input.get_float_input("Enter total amount: ")
        
        self._output.display("Group Members:")
        for member in group.members:
            self._output.display(f"- {member.name} ({member.email})")
        payer_email = self._input.get_input("Who paid? (enter email): ")

        payer = self._user_service.get_user(payer_email)
        if not payer or payer not in group.members:
            self._output.display("Error: Payer must be a valid member of the group.")
            return

        split_type = self._input.get_input("Split type (equal / percent / unequal): ").lower()
        details = self._collect_split_details(split_type, group.members, amount)
        if details is None and split_type in ['percent', 'unequal']:
             return # Error already printed in helper

        success, message = self._expense_service.add_expense(
            group, description, amount, payer, split_type, group.members, details
        )
        self._output.display(message)
        if success:
            GroupController(self._group_service, self._user_service, self._input, self._output).view_debts(group_name)

    def _collect_split_details(self, split_type: str, members: List[User], total_amount: float) -> Optional[Dict]:
        if split_type == 'percent':
            percentages = {}
            self._output.display("Enter percentages for each member:")
            for member in members:
                pct = self._input.get_float_input(f"  - {member.name}: ")
                percentages[member] = pct
            return {'percentages': percentages}
        elif split_type == 'unequal':
            shares = {}
            self._output.display("Enter custom amount for each member:")
            for member in members:
                share = self._input.get_float_input(f"  - {member.name}: ")
                shares[member] = share
            return {'shares': shares}
        elif split_type == 'equal':
            return {}
        else:
            self._output.display("Invalid split type selected.")
            return None


class SettlementController:
    """
    Handles settlement-related UI interactions.
    """

    def __init__(self, group_service: GroupService, user_service: UserService,
                 settlement_service: SettlementService, input_handler: IInputHandler,
                 output_handler: IOutputHandler):
        self._group_service = group_service
        self._user_service = user_service
        self._settlement_service = settlement_service
        self._input = input_handler
        self._output = output_handler

    def settle_up(self):
        self._output.display("\n--- Settle a Debt ---")
        group_name = self._input.get_input("Enter group name to settle debt in: ")
        group = self._group_service.get_group(group_name)

        if not group:
            self._output.display("Group not found!")
            return
            
        # Display current debts to guide user
        GroupController(self._group_service, self._user_service, self._input, self._output).view_debts(group_name)

        payer_email = self._input.get_input("Who is paying (enter email)? ")
        payee_email = self._input.get_input("Who is being paid (enter email)? ")
        amount = self._input.get_float_input("Enter settlement amount: ")

        payer = self._user_service.get_user(payer_email)
        payee = self._user_service.get_user(payee_email)

        if not payer or not payee or payer not in group.members or payee not in group.members:
            self._output.display("Error: Both users must be valid members of the group.")
            return

        success, message = self._settlement_service.settle_debt(group, payer, payee, amount)
        self._output.display(message)
        if success:
            GroupController(self._group_service, self._user_service, self._input, self._output).view_debts(group_name)


# ============================================================================
# MAIN APPLICATION - Dependency Injection Container
# ============================================================================

class SplitSmartSystem:
    """
    Main application orchestrator.
    DIP: All dependencies are injected, not created internally.
    """

    def __init__(self):
        # Initialize dependencies (Dependency Injection)
        self._input_handler = ConsoleInputHandler()
        self._output_handler = ConsoleOutputHandler()

        self._user_repository = InMemoryUserRepository()
        self._group_repository = InMemoryGroupRepository()
        self._debt_manager = DebtManager()

        self._user_service = UserService(self._user_repository)
        self._group_service = GroupService(self._group_repository, self._user_repository, self._debt_manager)
        self._expense_service = ExpenseService()
        self._settlement_service = SettlementService()

        self._user_controller = UserController(self._user_service, self._input_handler, self._output_handler)
        self._group_controller = GroupController(self._group_service, self._user_service, self._input_handler, self._output_handler)
        self._expense_controller = ExpenseController(self._group_service, self._user_service,
                                                     self._expense_service, self._input_handler, self._output_handler)
        self._settlement_controller = SettlementController(self._group_service, self._user_service,
                                                           self._settlement_service, self._input_handler, self._output_handler)

    def run(self):
        """Main application loop."""
        while True:
            self._display_menu()
            choice = self._input_handler.get_input("Enter choice: ")

            if choice == '1':
                self._user_controller.add_user()
            elif choice == '2':
                self._user_controller.list_users()
            elif choice == '3':
                self._group_controller.create_group()
            elif choice == '4':
                self._group_controller.list_groups()
            elif choice == '5':
                self._expense_controller.add_expense()
            elif choice == '6':
                self._group_controller.view_debts()
            elif choice == '7':
                self._settlement_controller.settle_up()
            elif choice == '8':
                confirm = self._input_handler.get_input("Are you sure you want to exit? (y/n): ").lower()
                if confirm == 'y':
                    self._output_handler.display("Exiting SplitSmart. Goodbye!")
                    break
            else:
                self._output_handler.display("Invalid choice. Please try again.")

    def _display_menu(self):
        """Display the main menu."""
        self._output_handler.display("\n" + "="*40)
        self._output_handler.display("          SplitSmart Menu")
        self._output_handler.display("="*40)
        self._output_handler.display("1. Add User")
        self._output_handler.display("2. List Users")
        self._output_handler.display("3. Create Group")
        self._output_handler.display("4. List Groups")
        self._output_handler.display("5. Add Expense")
        self._output_handler.display("6. View Group Debts")
        self._output_handler.display("7. Settle Up")
        self._output_handler.display("8. Exit")
        self._output_handler.display("="*40)


# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    app = SplitSmartSystem()
    app.run()