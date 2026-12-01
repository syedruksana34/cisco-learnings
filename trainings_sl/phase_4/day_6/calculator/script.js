const resultDisplay = document.querySelector("#result");
const expressionDisplay = document.querySelector("#expression");
const keypad = document.querySelector(".keypad");

let currentValue = "0";
let storedValue = null;
let pendingOperator = null;
let resetOnDigit = false;
let hasError = false;

const operatorLabels = { "+": "+", "-": "−", "*": "×", "/": "÷" };

function render() {
  resultDisplay.textContent = currentValue;
}

function resetCalculator() {
  currentValue = "0";
  storedValue = null;
  pendingOperator = null;
  resetOnDigit = false;
  hasError = false;
  expressionDisplay.textContent = "Ready when you are";
  render();
}

function setError(message) {
  currentValue = "Error";
  storedValue = null;
  pendingOperator = null;
  resetOnDigit = true;
  hasError = true;
  expressionDisplay.textContent = message;
  render();
}

function appendDigit(digit) {
  if (hasError || resetOnDigit) {
    currentValue = digit;
    resetOnDigit = false;
    hasError = false;
  } else if (currentValue === "0") {
    currentValue = digit;
  } else if (currentValue.replace("-", "").length < 15) {
    currentValue += digit;
  }
  render();
}

function appendDecimal() {
  if (hasError || resetOnDigit) {
    currentValue = "0.";
    resetOnDigit = false;
    hasError = false;
  } else if (!currentValue.includes(".")) {
    currentValue += ".";
  }
  render();
}

function calculate(leftValue, rightValue, operator) {
  if (operator === "+") return leftValue + rightValue;
  if (operator === "-") return leftValue - rightValue;
  if (operator === "*") return leftValue * rightValue;
  if (operator === "/") {
    if (rightValue === 0) return null;
    return leftValue / rightValue;
  }
  return rightValue;
}

function cleanNumber(value) {
  if (!Number.isFinite(value)) return null;
  return Number(value.toPrecision(12)).toString();
}

function chooseOperator(operator) {
  if (hasError) return;
  const inputValue = Number(currentValue);
  if (pendingOperator && !resetOnDigit) {
    const result = calculate(storedValue, inputValue, pendingOperator);
    const cleanResult = result === null ? null : cleanNumber(result);
    if (cleanResult === null) {
      setError("Cannot divide by zero");
      return;
    }
    currentValue = cleanResult;
    storedValue = Number(cleanResult);
  } else {
    storedValue = inputValue;
  }
  pendingOperator = operator;
  resetOnDigit = true;
  expressionDisplay.textContent = `${currentValue} ${operatorLabels[operator]}`;
  render();
}

function solve() {
  if (pendingOperator === null || storedValue === null || hasError) return;
  const rightValue = Number(currentValue);
  const leftValue = storedValue;
  const operator = pendingOperator;
  const result = calculate(leftValue, rightValue, operator);
  const cleanResult = result === null ? null : cleanNumber(result);
  if (cleanResult === null) {
    setError("Cannot divide by zero");
    return;
  }
  expressionDisplay.textContent = `${leftValue} ${operatorLabels[operator]} ${rightValue} =`;
  currentValue = cleanResult;
  storedValue = null;
  pendingOperator = null;
  resetOnDigit = true;
  render();
}

function toggleSign() {
  if (hasError || Number(currentValue) === 0) return;
  currentValue = currentValue.startsWith("-") ? currentValue.slice(1) : `-${currentValue}`;
  render();
}

function applyPercent() {
  if (hasError) return;
  const value = Number(currentValue);
  const percentValue = cleanNumber(value / 100);
  if (percentValue === null) {
    setError("Invalid number");
    return;
  }
  currentValue = percentValue;
  resetOnDigit = false;
  render();
}

function deleteDigit() {
  if (hasError) {
    resetCalculator();
    return;
  }
  if (resetOnDigit) {
    currentValue = "0";
    resetOnDigit = false;
  } else if (currentValue.length <= 1 || (currentValue.length === 2 && currentValue.startsWith("-"))) {
    currentValue = "0";
  } else {
    currentValue = currentValue.slice(0, -1);
  }
  render();
}

function handleAction(action, value) {
  if (action === "digit") appendDigit(value);
  if (action === "decimal") appendDecimal();
  if (action === "operator") chooseOperator(value);
  if (action === "equals") solve();
  if (action === "clear") resetCalculator();
  if (action === "delete") deleteDigit();
  if (action === "sign") toggleSign();
  if (action === "percent") applyPercent();
}

keypad.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  handleAction(button.dataset.action, button.dataset.value || button.dataset.operator);
});

document.addEventListener("keydown", (event) => {
  if (/^[0-9]$/.test(event.key)) appendDigit(event.key);
  else if (event.key === ".") appendDecimal();
  else if (["+", "-", "*", "/"].includes(event.key)) chooseOperator(event.key);
  else if (event.key === "Enter" || event.key === "=") solve();
  else if (event.key === "Backspace") deleteDigit();
  else if (event.key === "Escape") resetCalculator();
  else if (event.key === "%") applyPercent();
  else return;
  event.preventDefault();
});

render();
