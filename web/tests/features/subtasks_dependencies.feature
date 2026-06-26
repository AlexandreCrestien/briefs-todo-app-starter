Feature: Subtasks and dependencies (frontend)
  As a user I want the frontend api client to manage
  subtasks and dependencies correctly.

  Scenario: List subtasks for a todo
    Given the fetch mock returns a list of 2 subtasks
    When the api requests subtasks for todo id 1
    Then the result is an array of 2 items

  Scenario: Create a subtask under a parent todo
    Given the fetch mock returns a 201 subtask response
    When the api creates a subtask under todo id 1
    Then the result has the correct title and parent id

  Scenario: Add a dependency between two todos
    Given the fetch mock returns a 201 dependency response
    When the api adds blocker id 2 to todo id 1
    Then the dependency response contains blocker and blocked ids

  Scenario: Get dependency info for a todo
    Given the fetch mock returns a dependency info response
    When the api requests dependency info for todo id 1
    Then the response has blockers and blocking arrays
