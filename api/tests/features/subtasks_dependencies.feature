Feature: Subtasks and dependencies
  As a user I want to create subtasks and define dependencies between todos
  so that I can manage complex multi-step work.

  Scenario: Create a subtask linked to a parent todo
    Given a parent todo titled "Build API"
    When a subtask titled "Write models" is created under the parent
    Then the subtask is returned with the parent id set
    And the parent subtask list contains the new subtask

  Scenario: Define a blocking dependency between todos
    Given a todo titled "Deploy to production"
    And a todo titled "Write tests"
    When "Write tests" is added as a blocker of "Deploy to production"
    Then the dependency is created with status 201
    And the blockers list of "Deploy to production" includes "Write tests"

  Scenario: Parent progress updates when subtasks are completed
    Given a parent todo titled "Launch product"
    And 2 subtasks are created under that parent
    When 1 subtask is marked as completed
    Then the parent todo progress is 50
    When both subtasks are marked as completed
    Then the parent todo progress is 100
    And the parent todo is automatically completed
