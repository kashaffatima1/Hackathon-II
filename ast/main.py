#!/usr/bin/env python3
"""
Phase I: In-Memory Python Console Todo Application

This is a command-line interface (CLI) todo application that stores tasks in memory only.
No persistence beyond application runtime is implemented.
"""

import datetime
import re
import sys
from typing import Dict, List, Optional, Union


class Task:
    """Represents a single todo task with all required attributes."""

    def __init__(self, task_id: str, title: str, description: str = "",
                 status: str = "pending", priority: str = "medium",
                 due_date: Optional[datetime.datetime] = None):
        """
        Initialize a Task object.

        Args:
            task_id: Unique identifier for the task
            title: Required title of the task
            description: Optional description of the task
            status: Task status ("pending" or "completed")
            priority: Task priority ("low", "medium", "high")
            due_date: Optional due date for the task
        """
        self.id = task_id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.created_at = datetime.datetime.now()
        self.due_date = due_date

    def to_dict(self) -> Dict:
        """Convert task to dictionary representation."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "created_at": self.created_at.isoformat(),
            "due_date": self.due_date.isoformat() if self.due_date else None
        }

    def __str__(self) -> str:
        """String representation of the task for display."""
        status_symbol = "✓" if self.status == "completed" else "○"
        due_str = f" (Due: {self.due_date.strftime('%Y-%m-%d')})" if self.due_date else ""
        return f"{status_symbol} [{self.priority.upper()}] {self.id}: {self.title}{due_str}"


class TaskManager:
    """Manages in-memory storage and operations for tasks."""

    def __init__(self):
        """Initialize the task manager with empty storage."""
        self.tasks: Dict[str, Task] = {}
        self.next_id = 1

    def generate_id(self) -> str:
        """Generate a unique ID for a new task."""
        task_id = str(self.next_id)
        self.next_id += 1
        return task_id

    def add_task(self, title: str, description: str = "", priority: str = "medium",
                 due_date_str: Optional[str] = None) -> str:
        """
        Add a new task to the collection.

        Args:
            title: Task title
            description: Task description (optional)
            priority: Task priority (low, medium, high)
            due_date_str: Due date in YYYY-MM-DD format (optional)

        Returns:
            The ID of the newly created task
        """
        # Validate priority
        if priority not in ["low", "medium", "high"]:
            priority = "medium"  # Default to medium if invalid

        # Parse due date if provided
        due_date = None
        if due_date_str:
            try:
                due_date = datetime.datetime.strptime(due_date_str, "%Y-%m-%d")
            except ValueError:
                raise ValueError(f"Invalid date format: {due_date_str}. Use YYYY-MM-DD.")

        # Create task with unique ID
        task_id = self.generate_id()
        task = Task(
            task_id=task_id,
            title=title,
            description=description,
            priority=priority,
            due_date=due_date
        )

        self.tasks[task_id] = task
        return task_id

    def get_task(self, task_id: str) -> Optional[Task]:
        """
        Retrieve a task by its ID.

        Args:
            task_id: The ID of the task to retrieve

        Returns:
            The Task object if found, None otherwise
        """
        return self.tasks.get(task_id)

    def list_tasks(self, status_filter: Optional[str] = None,
                   priority_filter: Optional[str] = None) -> List[Task]:
        """
        List tasks with optional filtering.

        Args:
            status_filter: Filter by status ("pending", "completed", "all")
            priority_filter: Filter by priority ("low", "medium", "high", "all")

        Returns:
            List of tasks matching the filters
        """
        tasks = list(self.tasks.values())

        # Apply status filter
        if status_filter and status_filter != "all":
            if status_filter in ["pending", "completed"]:
                tasks = [task for task in tasks if task.status == status_filter]

        # Apply priority filter
        if priority_filter and priority_filter != "all":
            if priority_filter in ["low", "medium", "high"]:
                tasks = [task for task in tasks if task.priority == priority_filter]

        return tasks

    def update_task(self, task_id: str, **kwargs) -> bool:
        """
        Update task attributes.

        Args:
            task_id: ID of the task to update
            **kwargs: Attributes to update (title, description, status, priority, due_date)

        Returns:
            True if task was updated, False if task not found
        """
        if task_id not in self.tasks:
            return False

        task = self.tasks[task_id]

        # Update attributes if provided
        if "title" in kwargs:
            task.title = kwargs["title"]
        if "description" in kwargs:
            task.description = kwargs["description"]
        if "status" in kwargs:
            if kwargs["status"] in ["pending", "completed"]:
                task.status = kwargs["status"]
        if "priority" in kwargs:
            if kwargs["priority"] in ["low", "medium", "high"]:
                task.priority = kwargs["priority"]
        if "due_date" in kwargs and kwargs["due_date"]:
            try:
                task.due_date = datetime.datetime.strptime(kwargs["due_date"], "%Y-%m-%d")
            except ValueError:
                raise ValueError(f"Invalid date format: {kwargs['due_date']}. Use YYYY-MM-DD.")

        return True

    def delete_task(self, task_id: str) -> bool:
        """
        Delete a task by its ID.

        Args:
            task_id: ID of the task to delete

        Returns:
            True if task was deleted, False if task not found
        """
        if task_id in self.tasks:
            del self.tasks[task_id]
            return True
        return False

    def complete_task(self, task_id: str) -> bool:
        """
        Mark a task as completed.

        Args:
            task_id: ID of the task to mark as completed

        Returns:
            True if task was updated, False if task not found
        """
        if task_id in self.tasks:
            self.tasks[task_id].status = "completed"
            return True
        return False

    def pending_task(self, task_id: str) -> bool:
        """
        Mark a completed task as pending again.

        Args:
            task_id: ID of the task to mark as pending

        Returns:
            True if task was updated, False if task not found
        """
        if task_id in self.tasks:
            self.tasks[task_id].status = "pending"
            return True
        return False


class CLIHandler:
    """Handles command-line interface interactions."""

    def __init__(self):
        """Initialize the CLI handler with a task manager."""
        self.task_manager = TaskManager()
        self.running = True

    def parse_command(self, user_input: str) -> List[str]:
        """
        Parse user input into command and arguments.
        Handles quoted strings as single arguments.

        Args:
            user_input: Raw user input string

        Returns:
            List of command and arguments
        """
        # Regular expression to match quoted strings or whitespace-separated words
        pattern = r'"([^"]*)"|\'([^\']*)\'|(\S+)'
        matches = re.findall(pattern, user_input.strip())

        # Extract the actual matched text from the three capture groups
        args = []
        for match in matches:
            # Each match is a tuple of (quoted_double, quoted_single, unquoted)
            arg = match[0] or match[1] or match[2]
            args.append(arg)

        return args

    def execute_command(self, args: List[str]) -> str:
        """
        Execute a command based on parsed arguments.

        Args:
            args: List of command and arguments

        Returns:
            Response message to display to user
        """
        if not args:
            return "No command provided. Type 'help' for available commands."

        command = args[0].lower()

        try:
            if command == "add":
                return self.handle_add(args[1:])
            elif command == "list":
                return self.handle_list(args[1:])
            elif command == "update":
                return self.handle_update(args[1:])
            elif command == "delete":
                return self.handle_delete(args[1:])
            elif command in ["complete", "done"]:
                return self.handle_complete(args[1:])
            elif command in ["pending", "undo"]:
                return self.handle_pending(args[1:])
            elif command == "help":
                return self.handle_help(args[1:])
            elif command in ["exit", "quit"]:
                return self.handle_exit()
            else:
                return f"Unknown command: '{command}'. Type 'help' for available commands."
        except Exception as e:
            return f"Error executing command: {str(e)}"

    def handle_add(self, args: List[str]) -> str:
        """Handle the 'add' command."""
        if len(args) < 1:
            return "Usage: add \"task title\" [description] [priority] [due_date]"

        title = args[0]
        description = ""
        priority = "medium"
        due_date = None

        # Parse additional arguments
        if len(args) > 1:
            description = args[1]
        if len(args) > 2:
            priority_arg = args[2].lower()
            if priority_arg in ["low", "medium", "high"]:
                priority = priority_arg
            else:
                # Check if it's a date instead
                try:
                    datetime.datetime.strptime(priority_arg, "%Y-%m-%d")
                    due_date = priority_arg
                except ValueError:
                    return f"Invalid priority: {priority_arg}. Use low, medium, or high."
        if len(args) > 3:
            due_date = args[3]

        try:
            task_id = self.task_manager.add_task(title, description, priority, due_date)
            return f"Task added successfully with ID: {task_id}"
        except ValueError as e:
            return str(e)

    def handle_list(self, args: List[str]) -> str:
        """Handle the 'list' command."""
        status_filter = None
        priority_filter = None

        if len(args) > 0:
            if args[0].lower() in ["pending", "completed", "all"]:
                status_filter = args[0].lower()
            elif args[0].lower() in ["low", "medium", "high"]:
                priority_filter = args[0].lower()

        if len(args) > 1:
            if args[1].lower() in ["low", "medium", "high", "all"]:
                priority_filter = args[1].lower()
            elif args[1].lower() in ["pending", "completed", "all"]:
                status_filter = args[1].lower()

        tasks = self.task_manager.list_tasks(status_filter, priority_filter)

        if not tasks:
            if status_filter or priority_filter:
                return f"No tasks found with filters: status={status_filter}, priority={priority_filter}"
            else:
                return "No tasks found."

        # Sort tasks by priority and creation date
        priority_order = {"high": 0, "medium": 1, "low": 2}
        tasks.sort(key=lambda t: (priority_order.get(t.priority, 999), t.created_at))

        result = []
        result.append("ID  | Status | Priority | Title")
        result.append("-" * 50)

        for task in tasks:
            status_symbol = "✓" if task.status == "completed" else "○"
            result.append(f"{task.id:<3} | {status_symbol:<6} | {task.priority.upper():<8} | {task.title}")

        return "\n".join(result)

    def handle_update(self, args: List[str]) -> str:
        """Handle the 'update' command."""
        if len(args) < 2:
            return "Usage: update <task_id> [field=value] [field=value]..."

        task_id = args[0]
        updates = {}

        # Parse field=value pairs
        for arg in args[1:]:
            if "=" in arg:
                field, value = arg.split("=", 1)
                field = field.lower().strip()
                value = value.strip()

                if field in ["title", "description", "status", "priority", "due_date"]:
                    updates[field] = value
                else:
                    return f"Invalid field: {field}. Valid fields: title, description, status, priority, due_date"
            else:
                return f"Invalid format: {arg}. Use field=value format."

        if not updates:
            return "No valid updates provided."

        try:
            success = self.task_manager.update_task(task_id, **updates)
            if success:
                return f"Task {task_id} updated successfully"
            else:
                return f"Task with ID {task_id} not found"
        except ValueError as e:
            return str(e)

    def handle_delete(self, args: List[str]) -> str:
        """Handle the 'delete' command."""
        if len(args) != 1:
            return "Usage: delete <task_id>"

        task_id = args[0]
        success = self.task_manager.delete_task(task_id)

        if success:
            return f"Task {task_id} deleted successfully"
        else:
            return f"Task with ID {task_id} not found"

    def handle_complete(self, args: List[str]) -> str:
        """Handle the 'complete' command."""
        if len(args) != 1:
            return "Usage: complete <task_id>"

        task_id = args[0]
        success = self.task_manager.complete_task(task_id)

        if success:
            return f"Task {task_id} marked as completed"
        else:
            return f"Task with ID {task_id} not found"

    def handle_pending(self, args: List[str]) -> str:
        """Handle the 'pending' command."""
        if len(args) != 1:
            return "Usage: pending <task_id>"

        task_id = args[0]
        success = self.task_manager.pending_task(task_id)

        if success:
            return f"Task {task_id} marked as pending"
        else:
            return f"Task with ID {task_id} not found"

    def handle_help(self, args: List[str]) -> str:
        """Handle the 'help' command."""
        if not args:
            help_text = """
Available commands:
  add "title" [description] [priority] [due_date] - Add a new task
  list [status] [priority] - List tasks with optional filters
  update <id> [field=value]... - Update task attributes
  delete <id> - Delete a task
  complete <id> - Mark task as completed
  pending <id> - Mark completed task as pending
  help [command] - Show help information
  exit/quit - Exit the application

Examples:
  add "Buy groceries" "Milk, bread, eggs" high
  list
  list completed
  update 1 title="Updated title" priority=high
  complete 1
  delete 1
            """
            return help_text.strip()
        else:
            command = args[0].lower()
            if command == "add":
                return "add \"title\" [description] [priority] [due_date] - Add a new task\nPriority: low, medium, high (default: medium)\nDue date: YYYY-MM-DD format"
            elif command == "list":
                return "list [status] [priority] - List tasks with optional filters\nStatus: all, pending, completed (default: all)\nPriority: all, low, medium, high (default: all)"
            elif command == "update":
                return "update <id> [field=value]... - Update task attributes\nFields: title, description, status, priority, due_date"
            elif command == "delete":
                return "delete <id> - Delete a task"
            elif command in ["complete", "done"]:
                return "complete <id> - Mark task as completed"
            elif command in ["pending", "undo"]:
                return "pending <id> - Mark completed task as pending"
            elif command in ["exit", "quit"]:
                return "exit or quit - Exit the application"
            else:
                return f"No help available for command: {command}"

    def handle_exit(self) -> str:
        """Handle the 'exit' command."""
        self.running = False
        return "Goodbye! All data will be lost when the application exits."

    def run(self):
        """Run the main application loop."""
        print("Welcome to the In-Memory Python Console Todo Application!")
        print("Type 'help' for available commands or 'exit' to quit.")

        while self.running:
            try:
                user_input = input("\ntodo> ").strip()
                if not user_input:
                    continue

                args = self.parse_command(user_input)
                response = self.execute_command(args)
                print(response)

            except KeyboardInterrupt:
                print("\nGoodbye! All data will be lost when the application exits.")
                break
            except EOFError:
                print("\nGoodbye! All data will be lost when the application exits.")
                break


def main():
    """Main entry point for the application."""
    cli = CLIHandler()
    cli.run()


if __name__ == "__main__":
    main()