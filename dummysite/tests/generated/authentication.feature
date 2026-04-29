Feature: Login Failed Scenarios

Scenario: Incorrect username provided
  Given I navigate to the TechMart login page
  When I enter an incorrect username and correct password
  Then I should see an error message for the incorrect username

Scenario: Correct username and incorrect password
  Given I navigate to the TechMart login page
  When I enter the correct username and an incorrect password
  Then I should see an error message for the incorrect password

Scenario: Incorrect credentials and empty fields
  Given I navigate to the TechMart login page
  When I leave both username and password fields empty
  Then I should see error messages for each field requiring input

Scenario: Invalid character in username or password
  Given I navigate to the TechMart login page
  When I enter a username containing invalid characters or a password with special characters that are not allowed
  Then I should see an error message indicating invalid format for either the username or password

Scenario: Account locked due to multiple failed attempts
  Given I navigate to the TechMart login page after multiple unsuccessful login attempts
  When I enter an incorrect username and password again
  Then I should see a message indicating that my account is temporarily locked due to too many failed login attempts. I should also receive instructions on how to reset my password or contact support for assistance.