Feature: Login and avatar management (frontend)
  As a user I want the frontend api client to handle
  registration, login, logout, and avatar upload correctly.

  Scenario: Register a new user via the api client
    Given the fetch mock returns a 201 user response
    When the api registers a user with email and password
    Then the result contains the user email and id

  Scenario: Login returns an access token
    Given the fetch mock returns a 200 token response
    When the api logs in with email and password
    Then the result contains an access token string

  Scenario: Login failure throws an error
    Given the fetch mock returns a 401 response
    When the api attempts to log in
    Then an error is thrown with status 401

  Scenario: Logout clears the api token
    Given the user has a valid token in the api client
    When the api client calls logout
    Then the token is cleared and the logout response is ok

  Scenario: Avatar upload sends multipart form data
    Given the fetch mock returns a 200 user response with avatar url
    When the api uploads an avatar file for the authenticated user
    Then the result contains an avatar url
