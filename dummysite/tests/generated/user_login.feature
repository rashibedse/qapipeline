Feature: User Login

Scenario: Successful login with valid credentials
  Given I am on the login page
  When I enter a valid email
  And I enter a valid password
  And I click login
  Then I should be logged in

Scenario: Unsuccessful login with invalid email
  Given I am on the login page
  When I enter an invalid email
  And I enter a valid password
  And I click login
  Then I should see error message for email

Scenario: Unsuccessful login with invalid password
  Given I am on the login page
  When I enter a valid email
  And I enter an invalid password
  And I click login
  Then I should see error message for password