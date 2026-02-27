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
  gap: 14px;
}

.card-timeline__add-comment {
  border: 1.5px solid #e8eaed;
  border-radius: 12px;
  overflow: hidden;
  transition: border-color 0.2s;
}

.card-timeline__add-comment:focus-within {
  border-color: #6366f1;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.08);
}

.card-timeline__comment-input {
  width: 100%;
  border: none;
  outline: none;
  padding: 12px 14px;
  font-size: 1.3rem;
  font-family: inherit;
  resize: none;
  background: #ffffff;
  color: #1a1d21;
  box-sizing: border-box;
}

.card-timeline__comment-input--small {
  font-size: 1.25rem;
  padding: 10px 12px;
}

.card-timeline__comment-input::placeholder {
  color: #b0b5be;
}

.card-timeline__comment-actions {
  display: flex;
  gap: 8px;
  padding: 8px 12px;
  background: #f8f9fa;
  border-top: 1px solid rgba(0, 0, 0, 0.04);
}

.card-timeline__comment-submit {
  padding: 6px 14px;
  font-size: 1.25rem;
  font-weight: 600;
  background: #6366f1;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s;
}

.card-timeline__comment-submit:hover:not(:disabled) {
  background: #5558e6;
}

.card-timeline__comment-submit:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.card-timeline__cancel-btn {
  padding: 6px 14px;
  font-size: 1.25rem;
  font-weight: 500;
  background: transparent;
  color: #6b7280;
  border: 1.5px solid #e8eaed;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s;
}

.card-timeline__cancel-btn:hover {
  background: #f3f4f6;
}

.card-timeline__entries {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.card-timeline__entry {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}

.card-timeline__entry-icon {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #f3f4f6;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.15rem;
  font-weight: 700;
  color: #9ca3af;
  flex-shrink: 0;
  margin-top: 2px;
}

.card-timeline__entry-icon--comment {
  background: #f0f0ff;
  color: #6366f1;
}

.card-timeline__entry-body {
  flex: 1;
  min-width: 0;
}

.card-timeline__entry-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  flex-wrap: wrap;
}

.card-timeline__entry-user {
  font-size: 1.25rem;
  font-weight: 600;
  color: #374151;
}

.card-timeline__entry-time {
  font-size: 1.15rem;
  color: #b0b5be;
  font-weight: 450;
}

.card-timeline__entry-text {
  font-size: 1.3rem;
  color: #4b5563;
  line-height: 1.5;
  word-break: break-word;
}

.card-timeline__entry-text--comment {
  color: #1a1d21;
  background: #f8f9fa;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid rgba(0, 0, 0, 0.04);
  font-weight: 450;
}

.card-timeline__replies {
  margin-top: 8px;
  padding-left: 14px;
  border-left: 2px solid #e8eaed;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.card-timeline__reply {
  font-size: 1.25rem;
}

.card-timeline__reply-btn {
  margin-top: 6px;
  font-size: 1.15rem;
  font-weight: 550;
  color: #6366f1;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
  transition: opacity 0.15s;
}

.card-timeline__reply-btn:hover {
  opacity: 0.7;
}

.card-timeline__reply-form {
  margin-top: 8px;
  border: 1.5px solid #e8eaed;
  border-radius: 10px;
  overflow: hidden;
}

.card-timeline__empty {
  font-size: 1.3rem;
  color: #b0b5be;
  text-align: center;
  padding: 20px;
  font-weight: 450;
}
</style>
