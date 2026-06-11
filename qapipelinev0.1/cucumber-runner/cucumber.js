module.exports = {
  default: {
    paths: ['../../dummysite/tests/generated/**/*.feature'],
    require: ['step-definitions/**/*.js'],
    format: ['progress'],
    timeout: 30000
  }
};
