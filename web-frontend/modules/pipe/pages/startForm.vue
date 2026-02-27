<template>
  <div class="start-form-page">
    <div v-if="pending" class="start-form-page__loading">
      <div class="start-form-page__spinner"></div>
      Loading form...
    </div>

    <div v-else-if="formError === 'not_found'" class="start-form-page__message start-form-page__message--error">
      <h2>Form not found</h2>
      <p>The form you are looking for does not exist or the link is invalid.</p>
    </div>

    <div v-else-if="formError === 'disabled'" class="start-form-page__message">
      <h2>Form unavailable</h2>
      <p>This form is not currently accepting submissions.</p>
    </div>

    <div v-else-if="formError" class="start-form-page__message start-form-page__message--error">
      <h2>Something went wrong</h2>
      <p>Unable to load the form. Please try again later.</p>
    </div>

    <div v-else-if="submitted" class="start-form-page__container">
      <StartFormSubmitted @reset="resetForm" />
      <StartFormPoweredBy />
    </div>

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

const submitted = ref(false)
const submitting = ref(false)
const submitError = ref(null)
const fieldValues = reactive({})
const fieldErrors = reactive({})
const formError = ref(null)

const { data: formData, pending } = await useAsyncData(
  `pipe-start-form-${token}`,
  async () => {
    try {
      const { data } = await StartFormService($client).getMetaInformation(token)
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

  submitError.value = null
  Object.keys(fieldErrors).forEach((k) => delete fieldErrors[k])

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
  background: #f1f5f9;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48px 16px;
}

.start-form-page__loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: #64748b;
  font-size: 1rem;
  padding: 48px;
  font-weight: 450;
}

.start-form-page__spinner {
  width: 24px;
  height: 24px;
  border: 2.5px solid #e2e8f0;
  border-top-color: #0d9488;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.start-form-page__message {
  max-width: 560px;
  width: 100%;
  background: #fff;
  border-radius: 12px;
  padding: 48px 32px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
  text-align: center;
}

.start-form-page__message h2 {
  font-size: 1.35rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0 0 8px;
  letter-spacing: -0.02em;
}

.start-form-page__message p {
  color: #64748b;
  margin: 0;
  font-size: 1rem;
}

.start-form-page__message--error h2 {
  color: #dc2626;
}

.start-form-page__container {
  max-width: 560px;
  width: 100%;
  background: #fff;
  border-radius: 12px;
  padding: 40px 32px 32px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
  animation: formFadeIn 0.4s ease;
}

@keyframes formFadeIn {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}

.start-form-page__header {
  margin-bottom: 28px;
}

.start-form-page__title {
  font-size: 1.5rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0 0 6px;
  letter-spacing: -0.025em;
}

.start-form-page__description {
  color: #475569;
  font-size: 0.95rem;
  margin: 0;
  line-height: 1.55;
}

.start-form-page__form {
  width: 100%;
}

.start-form-page__submit-error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  color: #991b1b;
  padding: 10px 12px;
  font-size: 0.9rem;
  margin-bottom: 16px;
  font-weight: 450;
}

.start-form-page__submit {
  width: 100%;
  padding: 12px;
  background: #0d9488;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
  letter-spacing: -0.01em;
}

.start-form-page__submit:hover:not(:disabled) {
  background: #0f766e;
}

.start-form-page__submit:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
