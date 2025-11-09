"""
SplitSmart - Expense Splitter Application with Streamlit GUI
Maintains all SOLID principles and functionality from the original CLI version
"""

import streamlit as st
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Optional


# ============================================================================
# INTERFACES - Following Interface Segregation Principle (ISP)
# ============================================================================

class SplitStrategy(ABC):
    """Interface for split calculation strategies."""

    @abstractmethod
    def cal_shares(self, amount: float, involved: List['User'], details: Dict = None) -> Dict['User', float]:
        """Calculate how much each user should pay."""
        pass


class IDebtManager(ABC):
    """Interface for debt management operations."""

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
    """Interface for user storage operations."""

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


# ============================================================================
# DOMAIN MODELS
# ============================================================================

class User:
    """Represents a user."""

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
# SPLIT STRATEGIES
# ============================================================================

class EqualSplit(SplitStrategy):
    """Equal split strategy."""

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
# DEBT MANAGER
# ============================================================================

class DebtManager(IDebtManager):
    """Manages debt calculations and updates."""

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
        """Net out circular debts between users."""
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
# TRANSACTIONS
# ============================================================================

class Transaction(ABC):
    """Base transaction class."""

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
        """Apply transaction to balances."""
        pass


class Expenses(Transaction):
    """Expense transaction."""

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
    """Settlement transaction."""

    def __init__(self, description: str, amount: float, payer: User, payee: User):
        super().__init__(description, amount, payer, [payer, payee])
        self._payee = payee

    @property
    def payee(self) -> User:
        return self._payee

    def apply(self, balances: Dict[User, Dict[User, float]], debt_manager: IDebtManager):
        """Apply settlement by reducing debt and netting balances."""
        debt_manager.simplify_debts(balances, self.payer, self.payee, self.amount)
        debt_manager.net_balances(balances)


# ============================================================================
# GROUP
# ============================================================================

class Group:
    """Represents a group of users."""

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
        """Get debt amount between two users."""
        return self._balances.get(user_a, {}).get(user_b, 0)


# ============================================================================
# REPOSITORIES
# ============================================================================

class InMemoryUserRepository(IUserRepository):
    """In-memory user storage."""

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
    """In-memory group storage."""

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
# SERVICES
# ============================================================================

class UserService:
    """User management service."""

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
    """Group management service."""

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
    """Expense management service."""

    def __init__(self):
        self._strategies = {
            'equal': EqualSplit(),
            'percent': PercentSplit(),
            'unequal': UnequalSplit()
        }

    def validate_split_details(self, split_type: str, amount: float,
                               details: Dict) -> tuple[bool, str]:
        """Validate split details before creating expense."""
        if split_type == 'percent':
            percentages = details.get('percentages', {})
            total_percent = sum(percentages.values())
            if abs(total_percent - 100) > 0.01:
                return False, f"Error: Percentages must total 100%. Current total: {total_percent}%"

        elif split_type == 'unequal':
            shares = details.get('shares', {})
            total_shares = sum(shares.values())
            if abs(total_shares - amount) > 0.01:
                return False, f"Error: Individual amounts must sum to total expense. Expected: Rs{amount}, Got: Rs{total_shares}"

        return True, ""

    def add_expense(self, group: Group, description: str, amount: float,
                    payer: User, split_type: str, involved: List[User], details: Dict = None) -> tuple[bool, str]:
        """Add an expense to a group."""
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
    """Settlement management service."""

    def settle_debt(self, group: Group, payer: User, payee: User, amount: float) -> tuple[bool, str]:
        """Record a settlement between two users."""
        current_debt = group.get_debt_between(payer, payee)

        if current_debt < 0.01:
            return False, f"Error: {payer.name} does not owe {payee.name} any money in this group."

        if amount > current_debt:
            return False, f"Error: Settlement amount (Rs{amount}) exceeds outstanding debt (Rs{round(current_debt, 2)})."

        settlement = Settlement("Settlement", amount, payer, payee)
        group.add_exp(settlement)
        return True, "Settlement recorded successfully!"


# ============================================================================
# STREAMLIT APPLICATION
# ============================================================================

def initialize_session_state():
    """Initialize session state variables."""
    if 'user_repository' not in st.session_state:
        st.session_state.user_repository = InMemoryUserRepository()
    if 'group_repository' not in st.session_state:
        st.session_state.group_repository = InMemoryGroupRepository()
    if 'debt_manager' not in st.session_state:
        st.session_state.debt_manager = DebtManager()
    if 'user_service' not in st.session_state:
        st.session_state.user_service = UserService(st.session_state.user_repository)
    if 'group_service' not in st.session_state:
        st.session_state.group_service = GroupService(
            st.session_state.group_repository,
            st.session_state.user_repository,
            st.session_state.debt_manager
        )
    if 'expense_service' not in st.session_state:
        st.session_state.expense_service = ExpenseService()
    if 'settlement_service' not in st.session_state:
        st.session_state.settlement_service = SettlementService()


def add_user_page():
    """Add user page."""
    st.subheader("Add New User")
    
    with st.form("add_user_form"):
        name = st.text_input("User Name")
        email = st.text_input("User Email")
        submitted = st.form_submit_button("Add User")
        
        if submitted:
            if not name or not email:
                st.error("Name and email cannot be empty.")
            else:
                user = st.session_state.user_service.create_user(name, email)
                if user:
                    st.success(f"User '{name}' added successfully!")
                else:
                    st.error("User with this email already exists or invalid input.")


def list_users_page():
    """List all users page."""
    st.subheader("All Users")
    
    users = st.session_state.user_service.get_all_users()
    if not users:
        st.info("No users have been added yet.")
    else:
        for user in users:
            st.write(f"- {user.name} ({user.email})")


def create_group_page():
    """Create group page."""
    st.subheader("Create New Group")
    
    users = st.session_state.user_service.get_all_users()
    if not users:
        st.warning("Please add users first before creating a group.")
        return
    
    with st.form("create_group_form"):
        group_name = st.text_input("Group Name")
        
        st.write("Select Group Members:")
        user_emails = [user.email for user in users]
        user_display = [f"{user.name} ({user.email})" for user in users]
        selected_members = st.multiselect("Members", user_display, key="group_members")
        
        submitted = st.form_submit_button("Create Group")
        
        if submitted:
            if not group_name:
                st.error("Group name cannot be empty.")
            elif not selected_members:
                st.error("Please select at least one member.")
            else:
                # Extract emails from display strings
                member_emails = [email.split('(')[1].split(')')[0] for email in selected_members]
                group = st.session_state.group_service.create_group(group_name, member_emails)
                if group:
                    st.success(f"Group '{group_name}' created successfully with {len(group.members)} member(s).")
                else:
                    st.error("Failed to create group. It may already exist or no valid members were found.")


def list_groups_page():
    """List all groups page."""
    st.subheader("All Groups")
    
    groups = st.session_state.group_service.get_all_groups()
    if not groups:
        st.info("No groups have been created yet.")
    else:
        for group in groups:
            member_names = ", ".join([member.name for member in group.members])
            st.write(f"- **{group.name}** (Members: {member_names})")


def add_expense_page():
    """Add expense page."""
    st.subheader("Add Expense")
    
    groups = st.session_state.group_service.get_all_groups()
    if not groups:
        st.warning("Please create a group first before adding expenses.")
        return
    
    group_names = [group.name for group in groups]
    selected_group_name = st.selectbox("Select Group", group_names, key="expense_group")
    
    group = st.session_state.group_service.get_group(selected_group_name)
    if not group:
        st.error("Group not found!")
        return
    
    description = st.text_input("Expense Description")
    amount = st.number_input("Total Amount", min_value=0.0, step=0.01)
    
    st.write("**Group Members:**")
    member_display = [f"{member.name} ({member.email})" for member in group.members]
    for display in member_display:
        st.write(f"- {display}")
    
    payer_display = st.selectbox("Who Paid?", member_display, key="payer")
    payer_email = payer_display.split('(')[1].split(')')[0]
    
    split_type = st.selectbox("Split Type", ["equal", "percent", "unequal"], key="split_type")
    
    details = {}
    if split_type == "percent":
        st.write("**Enter Percentages for Each Member:**")
        percentages = {}
        for member in group.members:
            pct = st.number_input(f"{member.name}", min_value=0.0, max_value=100.0, step=0.1, key=f"pct_{member.email}")
            percentages[member] = pct
        details = {'percentages': percentages}
    elif split_type == "unequal":
        st.write("**Enter Custom Amount for Each Member:**")
        shares = {}
        for member in group.members:
            share = st.number_input(f"{member.name}", min_value=0.0, step=0.01, key=f"share_{member.email}")
            shares[member] = share
        details = {'shares': shares}
    
    if st.button("Add Expense"):
        if not description:
            st.error("Description cannot be empty.")
        elif amount <= 0:
            st.error("Amount must be greater than 0.")
        else:
            payer = st.session_state.user_service.get_user(payer_email)
            if not payer or payer not in group.members:
                st.error("Payer must be a valid member of the group.")
            else:
                success, message = st.session_state.expense_service.add_expense(
                    group, description, amount, payer, split_type, group.members, details
                )
                if success:
                    st.success(message)
                    st.subheader(f"Current Debts in {group.name}")
                    display_debts(group)
                else:
                    st.error(message)


def view_debts_page():
    """View group debts page."""
    st.subheader("View Group Debts")
    
    groups = st.session_state.group_service.get_all_groups()
    if not groups:
        st.warning("No groups have been created yet.")
        return
    
    group_names = [group.name for group in groups]
    selected_group_name = st.selectbox("Select Group", group_names, key="view_debts_group")
    
    group = st.session_state.group_service.get_group(selected_group_name)
    if not group:
        st.error("Group not found!")
        return
    
    st.subheader(f"Debts for group: {group.name}")
    display_debts(group)


def display_debts(group: Group):
    """Display debts for a group."""
    debts = group.get_balance_summary()
    if not debts:
        st.info("No outstanding debts in this group!")
    else:
        for debtor, creditor, amount in debts:
            st.write(f"- {debtor.name} owes {creditor.name} Rs{amount}")


def settle_up_page():
    """Settle up page."""
    st.subheader("Settle a Debt")
    
    groups = st.session_state.group_service.get_all_groups()
    if not groups:
        st.warning("No groups have been created yet.")
        return
    
    group_names = [group.name for group in groups]
    selected_group_name = st.selectbox("Select Group", group_names, key="settle_group")
    
    group = st.session_state.group_service.get_group(selected_group_name)
    if not group:
        st.error("Group not found!")
        return
    
    st.subheader("Current Debts")
    display_debts(group)
    
    st.write("---")
    
    member_display = [f"{member.name} ({member.email})" for member in group.members]
    
    payer_display = st.selectbox("Who is Paying?", member_display, key="settle_payer")
    payee_display = st.selectbox("Who is Being Paid?", member_display, key="settle_payee")
    amount = st.number_input("Settlement Amount", min_value=0.0, step=0.01)
    
    if st.button("Settle Debt"):
        payer_email = payer_display.split('(')[1].split(')')[0]
        payee_email = payee_display.split('(')[1].split(')')[0]
        
        payer = st.session_state.user_service.get_user(payer_email)
        payee = st.session_state.user_service.get_user(payee_email)
        
        if not payer or not payee or payer not in group.members or payee not in group.members:
            st.error("Both users must be valid members of the group.")
        elif amount <= 0:
            st.error("Settlement amount must be greater than 0.")
        else:
            success, message = st.session_state.settlement_service.settle_debt(group, payer, payee, amount)
            if success:
                st.success(message)
                st.subheader("Updated Debts")
                display_debts(group)
            else:
                st.error(message)


def exit_page():
    """Displays an exit message."""
    st.subheader("Goodbye!")
    st.balloons()
    st.success("Thank you for using SplitSmart. You can now safely close this browser tab.")


def main():
    """Main application."""
    st.set_page_config(page_title="SplitSmart", layout="wide")
    
    initialize_session_state()
    
    st.title("SplitSmart - Expense Splitter")
    
    menu = [
        "Add User",
        "List Users",
        "Create Group",
        "List Groups",
        "Add Expense",
        "View Group Debts",
        "Settle Up",
        "Exit"
    ]
    
    choice = st.sidebar.selectbox("Menu", menu)
    
    if choice == "Add User":
        add_user_page()
    elif choice == "List Users":
        list_users_page()
    elif choice == "Create Group":
        create_group_page()
    elif choice == "List Groups":
        list_groups_page()
    elif choice == "Add Expense":
        add_expense_page()
    elif choice == "View Group Debts":
        view_debts_page()
    elif choice == "Settle Up":
        settle_up_page()
    elif choice == "Exit":
        exit_page()


if __name__ == "__main__":
    main()