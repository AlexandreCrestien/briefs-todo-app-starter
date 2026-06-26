Feature: Login and avatar management
  As a user I want to register, login, logout, and manage my avatar
  so that I can be identified across the application.

  Scenario: Register a new account and immediately upload an avatar
    Given a new user registers with email "eve@example.com"
    And the newly registered user is authenticated
    When the user uploads an avatar image
    Then the user profile contains an avatar url

  Scenario: Login with valid credentials
    Given a registered user with email "bob@example.com"
    When the user logs in with correct credentials
    Then the login succeeds with status 200
    And the response contains an access token

  Scenario: Login with wrong credentials is rejected
    Given a registered user with email "carol@example.com"
    When the user logs in with wrong credentials
    Then the login is rejected with status 401

  Scenario: Login and then logout
    Given a registered user with email "frank@example.com"
    And the user is authenticated
    When the user logs out
    Then the logout response is 200

  Scenario: Avatar is visible on todos assigned to the user
    Given a registered user with email "dave@example.com"
    And the user is authenticated
    When the user uploads an avatar image
    And the user creates a todo assigned to themselves
    Then the todo response includes the assigned user avatar url
