<template>
  <div class="card-timeline">
    <!-- Add comment form -->
    <div class="card-timeline__add-comment">
      <textarea
        v-model="newComment"
        class="card-timeline__comment-input"
        :placeholder="$t('detail.commentPlaceholder')"
        rows="2"
        @keydown.ctrl.enter="submitComment"
        @keydown.meta.enter="submitComment"
      ></textarea>
      <div class="card-timeline__comment-actions">
        <button
          class="card-timeline__comment-submit"
          :disabled="!newComment.trim() || submitting"
          @click="submitComment"
        >
          {{ submitting ? $t('detail.saving') : $t('detail.addComment') }}
        </button>
      </div>
    </div>

    <!-- Timeline entries -->
    <div class="card-timeline__entries">
      <div
        v-for="entry in mergedTimeline"
        :key="entry._key"
        class="card-timeline__entry"
        :class="`card-timeline__entry--${entry.type}`"
      >
        <!-- History entry -->
        <template v-if="entry.type === 'history'">
          <div class="card-timeline__entry-icon">
            <span>{{ historyIcon(entry.event_type) }}</span>
          </div>
          <div class="card-timeline__entry-body">
            <div class="card-timeline__entry-meta">
              <span class="card-timeline__entry-user">{{ entry.user_name || 'System' }}</span>
              <span class="card-timeline__entry-time">{{ formatTime(entry.created_on) }}</span>
            </div>
            <div class="card-timeline__entry-text">
              {{ historyLabel(entry) }}
            </div>
          </div>
        </template>

        <!-- Comment entry -->
        <template v-else-if="entry.type === 'comment'">
          <div class="card-timeline__entry-icon card-timeline__entry-icon--comment">
            <span>&#x1F4AC;</span>
          </div>
          <div class="card-timeline__entry-body">
            <div class="card-timeline__entry-meta">
              <span class="card-timeline__entry-user">{{ entry.user_name || 'Unknown' }}</span>
              <span class="card-timeline__entry-time">{{ formatTime(entry.created_on) }}</span>
            </div>
            <div class="card-timeline__entry-text card-timeline__entry-text--comment">
              {{ extractCommentText(entry.message) }}
            </div>
            <!-- Nested replies -->
            <div v-if="entry.replies && entry.replies.length > 0" class="card-timeline__replies">
              <div
                v-for="reply in entry.replies"
                :key="reply.id"
                class="card-timeline__reply"
              >
                <span class="card-timeline__entry-user">{{ reply.user_name || 'Unknown' }}</span>
                <span class="card-timeline__entry-time">{{ formatTime(reply.created_on) }}</span>
                <div class="card-timeline__entry-text">{{ extractCommentText(reply.message) }}</div>
              </div>
            </div>
            <!-- Reply button -->
            <button
              class="card-timeline__reply-btn"
              @click="startReply(entry)"
            >
              Reply
            </button>
            <!-- Reply input -->
            <div v-if="replyingTo === entry.id" class="card-timeline__reply-form">
              <textarea
                v-model="replyText"
                class="card-timeline__comment-input card-timeline__comment-input--small"
                placeholder="Write a reply..."
                rows="2"
                @keydown.ctrl.enter="submitReply(entry)"
                @keydown.meta.enter="submitReply(entry)"
              ></textarea>
              <div class="card-timeline__comment-actions">
                <button
                  class="card-timeline__comment-submit"
                  :disabled="!replyText.trim() || submittingReply"
                  @click="submitReply(entry)"
                >
                  {{ submittingReply ? $t('detail.saving') : 'Post Reply' }}
                </button>
                <button class="card-timeline__cancel-btn" @click="cancelReply">Cancel</button>
              </div>
            </div>
          </div>
        </template>
      </div>

      <!-- Empty state -->
      <div v-if="mergedTimeline.length === 0" class="card-timeline__empty">
        No activity yet.
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'CardDetailTimeline',

  props: {
    history: {
      type: Array,
      default: () => [],
    },
    comments: {
      type: Array,
      default: () => [],
    },
  },

  emits: ['add-comment', 'add-reply'],

  data() {
    return {
      newComment: '',
      submitting: false,
      replyingTo: null,
      replyText: '',
      submittingReply: false,
    }
  },

  computed: {
    mergedTimeline() {
      const entries = []

      // Tag history entries
      for (const h of this.history) {
        entries.push({
          ...h,
          type: 'history',
          _key: `history-${h.id}`,
          _sortDate: new Date(h.created_on).getTime(),
        })
      }

      // Tag comment entries (only top-level, replies are nested)
      for (const c of this.comments) {
        if (!c.parent_id) {
          entries.push({
            ...c,
            type: 'comment',
            _key: `comment-${c.id}`,
            _sortDate: new Date(c.created_on).getTime(),
          })
        }
      }

      // Sort descending (newest first)
      entries.sort((a, b) => b._sortDate - a._sortDate)

      return entries
    },
  },

  methods: {
    historyIcon(eventType) {
      const icons = {
        card_created: '+',
        phase_changed: '→',
        field_edited: '✎',
        deleted: '🗑',
        restored: '↩',
        comment_added: '💬',
      }
      return icons[eventType] || '•'
    },

    historyLabel(entry) {
      const type = entry.event_type
      const meta = entry.metadata || {}

      if (type === 'card_created') return this.$t('timeline.cardCreated')
      if (type === 'phase_changed') {
        return this.$t('timeline.phaseChanged', {
          from: meta.from_phase || '?',
          to: meta.to_phase || '?',
        })
      }
      if (type === 'field_edited') {
        return this.$t('timeline.fieldEdited', {
          field: meta.field_name || meta.field_id || 'field',
        })
      }
      if (type === 'deleted') return this.$t('timeline.deleted')
      if (type === 'restored') return this.$t('timeline.restored')
      return type
    },

    extractCommentText(message) {
      // Handle both plain strings and rich text JSON objects
      if (!message) return ''
      if (typeof message === 'string') return message
      if (typeof message === 'object') {
        // Try to extract text content from rich text JSON (Quill/ProseMirror format)
        if (message.ops) {
          return message.ops
            .filter((op) => typeof op.insert === 'string')
            .map((op) => op.insert)
            .join('')
            .trim()
        }
        if (message.content) {
          // ProseMirror-style
          const extractText = (node) => {
            if (node.type === 'text') return node.text || ''
            if (node.content) return node.content.map(extractText).join('')
            return ''
          }
          return extractText(message).trim()
        }
        return JSON.stringify(message)
      }
      return String(message)
    },

    formatTime(dateStr) {
      if (!dateStr) return ''
      try {
        const d = new Date(dateStr)
        return d.toLocaleString(undefined, {
          month: 'short',
          day: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
        })
      } catch (e) {
        return dateStr
      }
    },

    async submitComment() {
      if (!this.newComment.trim() || this.submitting) return
      this.submitting = true
      try {
        this.$emit('add-comment', { message: this.newComment.trim() })
        this.newComment = ''
      } finally {
        this.submitting = false
      }
    },

    startReply(comment) {
      this.replyingTo = comment.id
      this.replyText = ''
    },

    cancelReply() {
      this.replyingTo = null
      this.replyText = ''
    },

    async submitReply(comment) {
      if (!this.replyText.trim() || this.submittingReply) return
      this.submittingReply = true
      try {
        this.$emit('add-reply', {
          message: this.replyText.trim(),
          parentId: comment.id,
        })
        this.replyingTo = null
        this.replyText = ''
      } finally {
        this.submittingReply = false
      }
    },
  },
}
</script>

<style scoped>
.card-timeline {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.card-timeline__add-comment {
  border: 1px solid var(--color-neutral-200, #e5e7eb);
  border-radius: 6px;
  overflow: hidden;
}

.card-timeline__comment-input {
  width: 100%;
  border: none;
  outline: none;
  padding: 8px 10px;
  font-size: 0.8rem;
  font-family: inherit;
  resize: none;
  background: #ffffff;
  color: var(--color-neutral-800, #1f2937);
  box-sizing: border-box;
}

.card-timeline__comment-input--small {
  font-size: 0.75rem;
}

.card-timeline__comment-input::placeholder {
  color: var(--color-neutral-400, #9ca3af);
}

.card-timeline__comment-actions {
  display: flex;
  gap: 6px;
  padding: 6px 8px;
  background: var(--color-neutral-50, #f9fafb);
  border-top: 1px solid var(--color-neutral-100, #f3f4f6);
}

.card-timeline__comment-submit {
  padding: 4px 10px;
  font-size: 0.75rem;
  font-weight: 600;
  background: var(--color-primary-600, #4f46e5);
  color: #ffffff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s;
}

.card-timeline__comment-submit:hover:not(:disabled) {
  background: var(--color-primary-700, #4338ca);
}

.card-timeline__comment-submit:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.card-timeline__cancel-btn {
  padding: 4px 10px;
  font-size: 0.75rem;
  background: transparent;
  color: var(--color-neutral-500, #6b7280);
  border: 1px solid var(--color-neutral-200, #e5e7eb);
  border-radius: 4px;
  cursor: pointer;
}

.card-timeline__entries {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.card-timeline__entry {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.card-timeline__entry-icon {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--color-neutral-100, #f3f4f6);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--color-neutral-500, #6b7280);
  flex-shrink: 0;
  margin-top: 2px;
}

.card-timeline__entry-icon--comment {
  background: var(--color-primary-50, #eef2ff);
  color: var(--color-primary-600, #4f46e5);
}

.card-timeline__entry-body {
  flex: 1;
  min-width: 0;
}

.card-timeline__entry-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 3px;
  flex-wrap: wrap;
}

.card-timeline__entry-user {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--color-neutral-700, #374151);
}

.card-timeline__entry-time {
  font-size: 0.7rem;
  color: var(--color-neutral-400, #9ca3af);
}

.card-timeline__entry-text {
  font-size: 0.8rem;
  color: var(--color-neutral-600, #4b5563);
  line-height: 1.4;
  word-break: break-word;
}

.card-timeline__entry-text--comment {
  color: var(--color-neutral-800, #1f2937);
  background: var(--color-neutral-50, #f9fafb);
  padding: 6px 8px;
  border-radius: 6px;
  border: 1px solid var(--color-neutral-100, #f3f4f6);
}

.card-timeline__replies {
  margin-top: 6px;
  padding-left: 12px;
  border-left: 2px solid var(--color-neutral-200, #e5e7eb);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.card-timeline__reply {
  font-size: 0.75rem;
}

.card-timeline__reply-btn {
  margin-top: 4px;
  font-size: 0.7rem;
  color: var(--color-primary-600, #4f46e5);
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
}

.card-timeline__reply-btn:hover {
  text-decoration: underline;
}

.card-timeline__reply-form {
  margin-top: 6px;
  border: 1px solid var(--color-neutral-200, #e5e7eb);
  border-radius: 6px;
  overflow: hidden;
}

.card-timeline__empty {
  font-size: 0.8rem;
  color: var(--color-neutral-400, #9ca3af);
  text-align: center;
  padding: 16px;
}
</style>
