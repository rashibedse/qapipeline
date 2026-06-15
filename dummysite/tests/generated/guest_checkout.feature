Feature: Guest Checkout

  Scenario: Successful guest checkout
    Given I am on the product detail page
    When I add a valid product to the cart
    And I proceed to checkout
    And I enter a valid shipping address
    And I enter a valid billing address
    And I enter a valid email
    And I enter a valid phone number
    And I choose a payment method
    And I click submit order
    Then I should see the order confirmation page

  Scenario: Invalid shipping address leads to error
    Given I am on the product detail page
    When I add a valid product to the cart
    And I proceed to checkout
    And I enter an invalid shipping address
    And I enter a valid billing address
    And I enter a valid email
    And I enter a valid phone number
    And I choose a payment method
    And I click submit order
    Then I should see error message for shipping address

  Scenario: Invalid email leads to error
    Given I am on the product detail page
    When I add a valid product to the cart
    And I proceed to checkout
    And I enter a valid shipping address
    And I enter a valid billing address
    And I enter an invalid email
    And I enter a valid phone number
    And I choose a payment method
    And I click submit order
    Then I should see error message for email

  Scenario: Missing payment method leads to error
    Given I am on the product detail page
    When I add a valid product to the cart
    And I proceed to checkout
    And I enter a valid shipping address
    And I enter a valid billing address
    And I enter a valid email
    And I enter a valid phone number
    And I do not choose a payment method
    And I click submit order
    Then I should see error message for payment method

  Scenario: Order with no products leads to cart empty error
    Given I am on the product detail page
    When I proceed to checkout without adding any products to the cart
    And I enter a valid shipping address
    And I enter a valid billing address
    And I enter a valid email
    And I enter a valid phone number
    And I choose a payment method
    And I click submit order
    Then I should see error message for empty cart