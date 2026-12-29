<template>
  <v-dialog :model-value="modelValue" @update:model-value="$emit('update:modelValue', $event)" max-width="600px"
    persistent scrollable>
    <v-card class="component-dialog" rounded="sm">
      <v-card-title class="dialog-header pa-5">
        <div class="d-flex align-center ga-3">
          <v-avatar :color="isEdit ? 'primary' : 'success'" size="48" rounded="sm">
            <v-icon color="white" size="28">
              {{ isEdit ? 'mdi-pencil' : 'mdi-plus' }}
            </v-icon>
          </v-avatar>
          <div>
            <h2 class="text-h6 font-weight-bold mb-1">
              {{ isEdit ? 'Edit Component' : 'Add New Component' }}
            </h2>
            <p class="text-caption text-medium-emphasis mb-0">
              {{ isEdit ? 'Update component information' : 'Create a new component entry' }}
            </p>
          </div>
        </div>
      </v-card-title>

      <v-divider />

      <v-card-text class="pa-6" style="max-height: 600px;">
        <v-form ref="formRef" @submit.prevent="handleSubmit">
          <!-- Component Icon Upload Section -->
          <div class="text-center mb-6">
            <div class="position-relative d-inline-block">
              <v-avatar size="96" color="grey-lighten-4" class="component-icon-display" rounded="sm">
                <v-img v-if="imagePreview" :src="imagePreview" cover />
                <v-icon v-else size="48" color="grey-lighten-1">
                  mdi-chip
                </v-icon>
              </v-avatar>

              <BaseButton icon="mdi-camera" size="small" variant="contained" color="primary" class="upload-btn"
                @click="triggerFileInput" aria-label="Upload component image" />
            </div>

            <input ref="fileInput" type="file" accept="image/*" style="display: none" @change="handleFileUpload" />

            <p class="text-caption text-medium-emphasis mt-3 mb-0">
              {{ imagePreview ? 'Click camera icon to change' : 'Click camera icon to upload' }}
            </p>

            <BaseButton v-if="imagePreview" variant="text" size="small" color="error" @click="clearImage" class="mt-2">
              Remove Image
            </BaseButton>
          </div>

          <!-- Form Fields -->
          <v-row>
            <!-- Component Name -->
            <v-col cols="12">
              <BaseFormField label="Component Name" required helper-text="Enter a descriptive name">
                <v-text-field v-model="form.name" :rules="[rules.required]" variant="outlined" density="compact"
                  hide-details autofocus placeholder="e.g., Arduino Uno, Resistor 10k" rounded="sm">
                  <template #prepend-inner>
                    <v-icon size="20" color="primary">mdi-chip</v-icon>
                  </template>
                </v-text-field>
              </BaseFormField>
            </v-col>

            <!-- Category with Add Button -->
            <v-col cols="12" class="mt-4">
              <BaseFormField label="Category" required helper-text="Select or add a category">
                <div class="d-flex ga-2 align-center">
                  <v-autocomplete v-model="form.category_id" :items="categories" item-title="category_name"
                    item-value="category_id" :rules="[rules.required]" variant="outlined" density="compact"
                    hide-details style="flex: 1" placeholder="Select a category" rounded="sm">
                    <template #prepend-inner>
                      <v-icon size="20" color="primary">mdi-shape</v-icon>
                    </template>
                  </v-autocomplete>

                  <BaseButton icon="mdi-plus" variant="contained" color="primary" size="default"
                    @click="openAddCategoryDialog" aria-label="Add new category" class="add-quick-btn" />
                </div>
              </BaseFormField>
            </v-col>

            <!-- Storage Box with Add Button -->
            <v-col cols="12" class="mt-4">
              <BaseFormField label="Storage Box" required helper-text="Select storage location">
                <div class="d-flex ga-2 align-center">
                  <v-autocomplete v-model="form.box_id" :items="boxes" item-title="box_label" item-value="box_id"
                    :rules="[rules.required]" variant="outlined" density="compact" hide-details style="flex: 1"
                    placeholder="Select storage location" rounded="sm">
                    <template #prepend-inner>
                      <v-icon size="20" color="primary">mdi-package-variant</v-icon>
                    </template>
                  </v-autocomplete>

                  <BaseButton icon="mdi-plus" variant="contained" color="primary" size="default"
                    @click="openAddBoxDialog" aria-label="Add new storage box" class="add-quick-btn" />
                </div>
              </BaseFormField>
            </v-col>

            <!-- Min Stock Level -->
            <v-col cols="12" class="mt-4">
              <BaseFormField label="Min Stock Level" helper-text="Alert as Low Stock at or below this quantity (default 1)">
                <v-text-field v-model.number="form.min_stock_level" type="number" min="0" step="1"
                  :rules="[v => v === '' || v === null || Number(v) >= 0 || 'Must be 0 or greater']"
                  variant="outlined" density="compact" hide-details placeholder="1" rounded="sm">
                  <template #prepend-inner>
                    <v-icon size="20" color="primary">mdi-alert-outline</v-icon>
                  </template>
                </v-text-field>
              </BaseFormField>
            </v-col>

            <!-- Description -->
            <v-col cols="12" class="mt-4">
              <BaseFormField label="Description" helper-text="Add any additional details">
                <v-textarea v-model="form.description" variant="outlined" density="compact" rows="3" hide-details
                  placeholder="Add any additional details about this component..." counter maxlength="500" rounded="sm">
                  <template #prepend-inner>
                    <v-icon size="20" color="primary">mdi-text</v-icon>
                  </template>
                </v-textarea>
              </BaseFormField>
            </v-col>
          </v-row>
        </v-form>
      </v-card-text>

      <v-divider />

      <v-card-actions class="pa-4 justify-end ga-2">
        <BaseButton variant="outlined" color="secondary" size="large" @click="handleClose" :disabled="loading">
          Cancel
        </BaseButton>
        <BaseButton variant="contained" color="primary" size="large" @click="handleSubmit" :loading="loading"
          class="px-6">
          <v-icon class="mr-2">mdi-check</v-icon>
          {{ isEdit ? 'Update' : 'Create' }}
        </BaseButton>
      </v-card-actions>
    </v-card>

    <category-form-dialog v-model="showCategoryDialog" @success="handleCategorySuccess" />
    <box-form-dialog v-model="showBoxDialog" @success="handleBoxSuccess" />
  </v-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import CategoryFormDialog from '@/components/dialogs/CategoryFormDialog.vue'
import BoxFormDialog from '@/components/dialogs/BoxFormDialog.vue'
import { useNotification } from '@/composables/useNotification'

const props = defineProps({
  modelValue: Boolean,
  componentItem: Object,
  categories: Array,
  boxes: Array,
  initialName: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'success', 'category-added', 'box-added'])

const { error: notifyError } = useNotification()
const formRef = ref(null)
const fileInput = ref(null)
const loading = ref(false)
const imagePreview = ref(null)
const showCategoryDialog = ref(false)
const showBoxDialog = ref(false)

const form = ref({
  name: '',
  category_id: null,
  box_id: null,
  min_stock_level: 1,
  description: '',
  image_content: null,
  image_type: null,
  imaeg_name: null
})

const rules = {
  required: value => !!value || 'This field is required'
}

const isEdit = computed(() => !!props.componentItem?.component_id)

const triggerFileInput = () => {
  fileInput.value?.click()
}

const handleFileUpload = (event) => {
  const file = event.target.files[0]
  if (!file) return

  if (!file.type.startsWith('image/')) {
    notifyError('Please select a valid image file')
    return
  }

  if (file.size > 5 * 1024 * 1024) {
    notifyError('Image size must be less than 5MB')
    return
  }

  const reader = new FileReader()

  reader.onload = (e) => {
    const base64String = e.target.result.split(',')[1]
    const imageType = file.type.split('/')[1]

    form.value.image_content = base64String
    form.value.image_type = imageType
    form.value.imaeg_name = file.name
    imagePreview.value = e.target.result
  }

  reader.readAsDataURL(file)
}

const clearImage = () => {
  form.value.image_content = null
  form.value.image_type = null
  form.value.imaeg_name = null
  imagePreview.value = null
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

const resetForm = () => {
  form.value = {
    name: '',
    category_id: null,
    box_id: null,
    min_stock_level: 1,
    description: '',
    image_content: null,
    image_type: null,
    imaeg_name: null
  }
  imagePreview.value = null
  formRef.value?.resetValidation()
}

const openAddCategoryDialog = () => {
  showCategoryDialog.value = true
}

const handleCategorySuccess = (data) => {
  showCategoryDialog.value = false
  if (data?.id) form.value.category_id = data.id
  emit('category-added', data)
}

const openAddBoxDialog = () => {
  showBoxDialog.value = true
}

const handleBoxSuccess = (data) => {
  showBoxDialog.value = false
  if (data?.id) form.value.box_id = data.id
  emit('box-added', data)
}

watch(() => props.componentItem, (item) => {
  if (item) {
    form.value = {
      name: item.name || '',
      category_id: item.category_id || null,
      box_id: item.box_id || null,
      min_stock_level: item.min_stock_level ?? 1,
      description: item.description || '',
      image_content: null,
      image_type: item.image_type || null,
      imaeg_name: item.imaeg_name || null
    }
    if (item.filename) {
      imagePreview.value = item.filename
    }
  } else {
    resetForm()
  }
}, { immediate: true })

watch(() => props.modelValue, (newVal) => {
  if (newVal && !props.componentItem && props.initialName) {
    form.value.name = props.initialName
  } else if (!newVal) {
    setTimeout(resetForm, 300)
  }
})

const handleClose = () => {
  emit('update:modelValue', false)
}

const handleSubmit = async () => {
  const { valid } = await formRef.value.validate()
  if (!valid) return

  loading.value = true

  try {
    const submitData = {
      name: form.value.name,
      category_id: form.value.category_id,
      box_id: form.value.box_id,
      min_stock_level: Math.max(0, Math.floor(Number(form.value.min_stock_level ?? 1) || 0)),
      description: form.value.description || ''
    }

    if (form.value.image_content) {
      submitData.image_content = form.value.image_content
      submitData.image_type = form.value.image_type
      submitData.imaeg_name = form.value.imaeg_name
    }

    emit('success', {
      data: submitData,
      isEdit: isEdit.value,
      id: props.componentItem?.component_id
    })

    handleClose()
  } catch (error) {
    console.error('Form submission error:', error)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.component-dialog {
  overflow: hidden;
}

.dialog-header {
  background: var(--bg-canvas);
  color: var(--ink-primary);
}

.dialog-header .text-medium-emphasis {
  color: var(--ink-muted) !important;
}

.component-icon-display {
  border: 2px dashed var(--border-strong);
  transition: border-color 0.15s ease;
  position: relative;
}

.component-icon-display:hover {
  border-color: var(--accent);
}

.upload-btn {
  position: absolute;
  bottom: -4px;
  right: -4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  min-width: 36px !important;
  width: 36px;
  height: 36px;
  padding: 0 !important;
  border-radius: 50%;
}

.add-quick-btn {
  min-width: 46px !important;
  width: 46px;
  height: 46px;
  padding: 0 !important;
  border-radius: 4px;
  flex-shrink: 0;
}

:deep(.component-dialog .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
}

:deep(.component-dialog .v-btn .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
}

:deep(.component-dialog .v-btn__content) {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
}

:deep(.component-dialog .v-btn__content .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
  margin: 0 !important;
}

:deep(.component-dialog .v-field__prepend-inner) {
  padding-top: 8px !important;
  padding-right: 8px !important;
  display: flex !important;
  align-items: center !important;
}

:deep(.component-dialog .v-field__prepend-inner .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
  color: rgb(var(--v-theme-primary)) !important;
}

:deep(.upload-btn .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
  color: white !important;
  margin: 0 !important;
}

:deep(.add-quick-btn .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
  color: white !important;
  margin: 0 !important;
}

:deep(.base-button .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
}

:deep(.base-button .v-btn__content .v-icon) {
  opacity: 1 !important;
  display: inline-flex !important;
  margin: 0 !important;
}

:deep(.v-card-text) {
  overflow-y: auto;
}

:deep(.v-card-text::-webkit-scrollbar) {
  width: 8px;
}

:deep(.v-card-text::-webkit-scrollbar-track) {
  background: var(--bg-subtle);
}

:deep(.v-card-text::-webkit-scrollbar-thumb) {
  background: var(--border-strong);
  border-radius: 4px;
}

:deep(.v-card-text::-webkit-scrollbar-thumb:hover) {
  background: var(--ink-muted);
}
</style>
