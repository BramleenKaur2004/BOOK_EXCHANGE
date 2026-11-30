/**
 * Academic Book & Study Resource Exchange Hub
 * Minimal Vanilla JS Client-Side Validation Hints
 * Provides instant, accessible feedback prior to submission.
 */

document.addEventListener('DOMContentLoaded', function () {
  'use strict';

  // Helper: Create or update inline hint message element
  function showHint(input, message, type) {
    let hint = input.parentNode.querySelector('.js-field-hint');
    if (!hint) {
      hint = document.createElement('div');
      hint.className = 'js-field-hint';
      input.parentNode.appendChild(hint);
    }
    hint.className = 'js-field-hint field-hint-' + type;
    hint.textContent = message;

    if (type === 'error') {
      input.classList.add('is-invalid');
      input.classList.remove('is-valid');
    } else if (type === 'valid') {
      input.classList.add('is-valid');
      input.classList.remove('is-invalid');
    } else {
      input.classList.remove('is-invalid', 'is-valid');
    }
  }

  function clearHint(input) {
    const hint = input.parentNode.querySelector('.js-field-hint');
    if (hint) {
      hint.remove();
    }
    input.classList.remove('is-invalid', 'is-valid');
  }

  // 1. Live ISBN Validation Hint
  const isbnInput = document.querySelector('input[name="isbn"]');
  if (isbnInput) {
    isbnInput.addEventListener('input', function () {
      const val = isbnInput.value.trim().replace(/[\s\-]/g, '').toUpperCase();
      if (!val) {
        clearHint(isbnInput);
        return;
      }

      if (val.length === 10) {
        if (!/^\d{9}[\dX]$/.test(val)) {
          showHint(isbnInput, 'ISBN-10 must have 9 digits followed by a digit or X.', 'error');
          return;
        }
        let total = 0;
        for (let i = 0; i < 9; i++) {
          total += (10 - i) * parseInt(val[i], 10);
        }
        total += (val[9] === 'X' ? 10 : parseInt(val[9], 10));
        if (total % 11 === 0) {
          showHint(isbnInput, '✓ Valid ISBN-10 detected.', 'valid');
        } else {
          showHint(isbnInput, 'Invalid ISBN-10 check digit.', 'error');
        }
      } else if (val.length === 13) {
        if (!/^\d{13}$/.test(val)) {
          showHint(isbnInput, 'ISBN-13 must be numeric only.', 'error');
          return;
        }
        let total = 0;
        for (let i = 0; i < 12; i++) {
          total += parseInt(val[i], 10) * (i % 2 === 0 ? 1 : 3);
        }
        const expected = (10 - (total % 10)) % 10;
        if (parseInt(val[12], 10) === expected) {
          showHint(isbnInput, '✓ Valid ISBN-13 detected.', 'valid');
        } else {
          showHint(isbnInput, 'Invalid ISBN-13 check digit.', 'error');
        }
      } else {
        showHint(isbnInput, `Enter 10 or 13 digits (currently ${val.length} digits).`, 'info');
      }
    });
  }

  // 2. Return Date Verification (Strictly in future and <= 90 days)
  const returnDateInput = document.querySelector('input[name="return_date"]');
  if (returnDateInput) {
    returnDateInput.addEventListener('change', function () {
      if (!returnDateInput.value) {
        clearHint(returnDateInput);
        return;
      }
      const selectedDate = new Date(returnDateInput.value + 'T00:00:00');
      const today = new Date();
      today.setHours(0, 0, 0, 0);

      const diffTime = selectedDate - today;
      const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

      if (diffDays <= 0) {
        showHint(returnDateInput, 'Return date must be strictly in the future.', 'error');
      } else if (diffDays > 90) {
        showHint(returnDateInput, `Return date cannot exceed 90 days (selected ${diffDays} days).`, 'error');
      } else {
        showHint(returnDateInput, `✓ Target loan duration: ${diffDays} day${diffDays > 1 ? 's' : ''}.`, 'valid');
      }
    });
  }

  // 3. Borrow Request Message Character Counter
  const messageInput = document.querySelector('textarea[name="message"]');
  if (messageInput) {
    const minLength = 10;
    messageInput.addEventListener('input', function () {
      const len = messageInput.value.trim().length;
      if (len === 0) {
        clearHint(messageInput);
      } else if (len < minLength) {
        showHint(messageInput, `Needs at least ${minLength} characters (${minLength - len} more to go).`, 'error');
      } else {
        showHint(messageInput, `✓ Message length: ${len} characters.`, 'valid');
      }
    });
  }

  // 4. Client-side File Upload Size and Extension Checker
  const fileInputs = document.querySelectorAll('input[type="file"]');
  fileInputs.forEach(function (fileInput) {
    fileInput.addEventListener('change', function () {
      if (!fileInput.files || !fileInput.files[0]) {
        clearHint(fileInput);
        return;
      }
      const file = fileInput.files[0];
      const validExtensions = ['.jpg', '.jpeg', '.png', '.webp'];
      const fileExt = '.' + file.name.split('.').pop().toLowerCase();
      const maxBytes = 2 * 1024 * 1024; // 2 MB

      if (!validExtensions.includes(fileExt)) {
        showHint(fileInput, `Invalid file format "${fileExt}". Please choose JPG, PNG, or WEBP.`, 'error');
        fileInput.value = '';
        return;
      }

      if (file.size > maxBytes) {
        const sizeMb = (file.size / (1024 * 1024)).toFixed(1);
        showHint(fileInput, `File is too large (${sizeMb} MB). Maximum allowed size is 2 MB.`, 'error');
        fileInput.value = '';
        return;
      }

      showHint(fileInput, `✓ Selected "${file.name}" (${(file.size / 1024).toFixed(0)} KB).`, 'valid');
    });
  });

  // 5. Signup Password Match Hint
  const pwdInput = document.querySelector('input[name="password"]');
  const confirmPwdInput = document.querySelector('input[name="password_confirm"]');
  if (pwdInput && confirmPwdInput) {
    function checkPasswords() {
      if (!confirmPwdInput.value) {
        clearHint(confirmPwdInput);
        return;
      }
      if (pwdInput.value === confirmPwdInput.value) {
        showHint(confirmPwdInput, '✓ Passwords match.', 'valid');
      } else {
        showHint(confirmPwdInput, 'Passwords do not match.', 'error');
      }
    }
    pwdInput.addEventListener('input', checkPasswords);
    confirmPwdInput.addEventListener('input', checkPasswords);
  }

  // 6. Generic HTML5 required fields real-time validation on blur
  const requiredInputs = document.querySelectorAll('form.needs-validation input[required], form.needs-validation select[required], form.needs-validation textarea[required]');
  requiredInputs.forEach(function (input) {
    input.addEventListener('blur', function () {
      if (!input.value.trim()) {
        showHint(input, 'This field is required.', 'error');
      }
    });
    input.addEventListener('input', function () {
      if (input.value.trim() && input.classList.contains('is-invalid')) {
        clearHint(input);
      }
    });
  });
});
