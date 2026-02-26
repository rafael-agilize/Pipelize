<template>
  <div class="start-form-page">
    <!-- Loading state -->
    <div v-if="pending" class="start-form-page__loading">
      Loading form...
    </div>

    <!-- Error: form not found -->
    <div v-else-if="formError === 'not_found'" class="start-form-page__message start-form-page__message--error">
      <h2>Form not found</h2>
      <p>The form you are looking for does not exist or the link is invalid.</p>
    </div>

    <!-- Error: form disabled -->
    <div v-else-if="formError === 'disabled'" class="start-form-page__message">
      <h2>Form unavailable</h2>
      <p>This form is not currently accepting submissions.</p>
    </div>

    <!-- Generic error -->
    <div v-else-if="formError" class="start-form-page__message start-form-page__message--error">
      <h2>Something went wrong</h2>
      <p>Unable to load the form. Please try again later.</p>
    </div>

    <!-- Submitted confirmation -->
    <div v-else-if="submitted" class="start-form-page__container">
      <StartFormSubmitted @reset="resetForm" />
      <StartFormPoweredBy />
    </div>

    <!-- Form -->
    <div v-else-if="formData" class="start-form-page__container">
      <div class="start-form-page__header">
        <h1 v-if="formData.title" class="start-form-page__title">{{ formData.title }}</h1>
        <p v-if="formData.description" class="start-form-page__description">{{ formData.description }}</p>
      </div>

      <form class="start-form-page__form" @submit.prevent="handleSubmit">
        <StartFormGuestField
          v-for="fieldOpt in formData.field_options"
          :key="fieldOpt.field_id"
          :field="fieldOpt"
          :value="fieldValues[fieldOpt.field_id]"
          :error="fieldErrors[fieldOpt.field_id]"
          @update:value="fieldValues[fieldOpt.field_id] = $event"
        />

        <div v-if="submitError" class="start-form-page__submit-error">
          {{ submitError }}
        </div>

        <button
          type="submit"
          class="start-form-page__submit"
          :disabled="submitting"
        >
          {{ submitting ? 'Submitting...' : 'Submit' }}
        </button>
      </form>

      <StartFormPoweredBy />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRoute } from 'vue-router'
import { useAsyncData } from '#app'
import { useHead } from '#imports'
import StartFormService from '@baserow/modules/pipe/services/startForm'
import StartFormGuestField from '@baserow/modules/pipe/components/StartFormGuestField'
import StartFormSubmitted from '@baserow/modules/pipe/components/StartFormSubmitted'
import StartFormPoweredBy from '@baserow/modules/pipe/components/StartFormPoweredBy'

definePageMeta({
  layout: false,
})

const route = useRoute()
const nuxtApp = useNuxtApp()
const { $client } = nuxtApp

const token = route.params.token

// Reactive state
const submitted = ref(false)
const submitting = ref(false)
const submitError = ref(null)
const fieldValues = reactive({})
const fieldErrors = reactive({})
const formError = ref(null)

// Fetch form metadata
const { data: formData, pending } = await useAsyncData(
  `pipe-start-form-${token}`,
  async () => {
    try {
      const { data } = await StartFormService($client).getMetaInformation(token)
      // Initialize field values
      if (data.field_options) {
        data.field_options.forEach((opt) => {
          fieldValues[opt.field_id] = ''
        })
      }
      return data
    } catch (e) {
      const statusCode = e?.response?.status
      if (statusCode === 404) {
        formError.value = 'not_found'
      } else if (statusCode === 409) {
        formError.value = 'disabled'
      } else {
        formError.value = 'error'
      }
      return null
    }
  }
)

useHead(() => ({
  title: formData.value?.title || 'Form',
  bodyAttrs: {
    class: ['background-white'],
  },
  titleTemplate: '%s',
}))

async function handleSubmit() {
  if (submitting.value) return

  // Clear previous errors
  submitError.value = null
  Object.keys(fieldErrors).forEach((k) => delete fieldErrors[k])

  // Basic required field validation
  let hasError = false
  if (formData.value?.field_options) {
    for (const fieldOpt of formData.value.field_options) {
      if (fieldOpt.required) {
        const val = fieldValues[fieldOpt.field_id]
        if (val === '' || val === null || val === undefined) {
          fieldErrors[fieldOpt.field_id] = 'This field is required.'
          hasError = true
        }
      }
    }
  }

  if (hasError) return

  submitting.value = true

  try {
    await StartFormService($client).submit(token, { ...fieldValues })
    submitted.value = true
  } catch (e) {
    const statusCode = e?.response?.status
    if (statusCode === 429) {
      submitError.value = 'Too many submissions. Please try again later.'
    } else if (statusCode === 409) {
      submitError.value = 'This form is no longer accepting submissions.'
    } else if (e?.response?.data?.error) {
      submitError.value = e.response.data.detail || 'Submission failed. Please try again.'
    } else {
      submitError.value = 'Submission failed. Please try again.'
    }
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  submitted.value = false
  submitError.value = null
  Object.keys(fieldErrors).forEach((k) => delete fieldErrors[k])
  if (formData.value?.field_options) {
    formData.value.field_options.forEach((opt) => {
      fieldValues[opt.field_id] = ''
    })
  }
}
</script>

<style scoped>
.start-form-page {
  min-height: 100vh;
  background-color: #f9fafb;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48px 16px;
}

.start-form-page__loading {
  color: var(--color-neutral-500, #6b7280);
  font-size: 1rem;
  padding: 48px;
}

.start-form-page__message {
  max-width: 600px;
  width: 100%;
  background: #fff;
  border-radius: 8px;
  padding: 48px 32px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  text-align: center;
}

.start-form-page__message h2 {
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--color-neutral-900, #111827);
  margin: 0 0 8px;
}

.start-form-page__message p {
  color: var(--color-neutral-500, #6b7280);
  margin: 0;
}

.start-form-page__message--error h2 {
  color: var(--color-error-600, #dc2626);
}

.start-form-page__container {
  max-width: 600px;
  width: 100%;
  background: #fff;
  border-radius: 8px;
  padding: 48px 32px 32px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.start-form-page__header {
  margin-bottom: 32px;
}

.start-form-page__title {
  font-size: 1.6rem;
  font-weight: 700;
  color: var(--color-neutral-900, #111827);
  margin: 0 0 8px;
}

.start-form-page__description {
  color: var(--color-neutral-600, #4b5563);
  font-size: 0.9rem;
  margin: 0;
  line-height: 1.5;
}

.start-form-page__form {
  width: 100%;
}

.start-form-page__submit-error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 4px;
  color: var(--color-error-700, #b91c1c);
  padding: 10px 12px;
  font-size: 0.85rem;
  margin-bottom: 16px;
}

.start-form-page__submit {
  width: 100%;
  padding: 12px;
  background: var(--color-primary-600, #4f46e5);
  color: #fff;
  border: none;
  border-radius: 4px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}

.start-form-page__submit:hover:not(:disabled) {
  background: var(--color-primary-700, #4338ca);
}

.start-form-page__submit:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>
